from pathlib import Path

files = {
    "CMakeLists.txt": """cmake_minimum_required(VERSION 3.25)

project(fuchsia
    VERSION 0.1.0
    DESCRIPTION "Fuchsia IDE - Native AI-Native Development Environment"
    LANGUAGES CXX
)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

option(FUCHSIA_BUILD_TESTS "Build unit test suite" ON)
option(FUCHSIA_ENABLE_SANITIZERS "Enable ASan and UBSan on supported compilers" OFF)

include(cmake/CompilerOptions.cmake)

find_package(SDL3 CONFIG REQUIRED)
find_package(imgui CONFIG REQUIRED)
find_package(nlohmann_json CONFIG REQUIRED)
find_package(spdlog CONFIG REQUIRED)
find_package(unofficial-sqlite3 CONFIG REQUIRED)
find_package(OpenGL REQUIRED)

add_library(fuchsia_core STATIC
    src/core/platform/paths.cpp
    src/core/log/logger.cpp
    src/core/async/main_thread_dispatcher.cpp
    src/core/async/task_scheduler.cpp
    src/core/commands/command_registry.cpp
    src/core/config/config_manager.cpp
)

target_include_directories(fuchsia_core PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}/src
)

target_link_libraries(fuchsia_core PUBLIC
    nlohmann_json::nlohmann_json
    spdlog::spdlog
    unofficial::sqlite3::sqlite3
)

fuchsia_configure_target(fuchsia_core)

if(FUCHSIA_BUILD_TESTS)
    enable_testing()
    find_package(GTest CONFIG REQUIRED)

    add_executable(fuchsia_tests
        tests/core/test_event_bus.cpp
        tests/core/test_command_registry.cpp
        tests/core/test_async.cpp
        tests/core/test_config_manager.cpp
    )

    target_link_libraries(fuchsia_tests PRIVATE
        fuchsia_core
        GTest::gtest_main
    )

    fuchsia_configure_target(fuchsia_tests)

    include(GoogleTest)
    gtest_discover_tests(fuchsia_tests)
endif()
""",

    "src/core/platform/paths.hpp": """#pragma once

#include <filesystem>
#include <string_view>

namespace fuchsia::platform {

struct AppPaths {
    std::filesystem::path config_dir;
    std::filesystem::path cache_dir;
    std::filesystem::path log_dir;
};

[[nodiscard]] AppPaths resolve_app_paths(std::string_view app_name = "Fuchsia");

} // namespace fuchsia::platform
""",

    "src/core/platform/paths.cpp": """#include "core/platform/paths.hpp"

#include <cctype>
#include <cstdlib>

namespace fuchsia::platform {

namespace {

[[nodiscard]] std::filesystem::path get_env_path(const char* var_name) {
    if (const char* val = std::getenv(var_name); val != nullptr && *val != '\\0') {
        return std::filesystem::path(val);
    }
    return {};
}

} // namespace

AppPaths resolve_app_paths(std::string_view app_name) {
    AppPaths result;
    const std::string name(app_name);

#if defined(_WIN32)
    auto app_data = get_env_path("APPDATA");
    auto local_app_data = get_env_path("LOCALAPPDATA");
    if (app_data.empty()) {
        app_data = std::filesystem::temp_directory_path();
    }
    if (local_app_data.empty()) {
        local_app_data = app_data;
    }
    result.config_dir = app_data / name;
    result.cache_dir = local_app_data / name / "Cache";
    result.log_dir = local_app_data / name / "Logs";

#elif defined(__APPLE__)
    auto home = get_env_path("HOME");
    if (home.empty()) {
        home = std::filesystem::temp_directory_path();
    }
    result.config_dir = home / "Library" / "Application Support" / name;
    result.cache_dir = home / "Library" / "Caches" / name;
    result.log_dir = home / "Library" / "Logs" / name;

#else
    auto home = get_env_path("HOME");
    if (home.empty()) {
        home = std::filesystem::temp_directory_path();
    }
    auto xdg_config = get_env_path("XDG_CONFIG_HOME");
    auto xdg_cache = get_env_path("XDG_CACHE_HOME");
    auto xdg_state = get_env_path("XDG_STATE_HOME");

    std::string lower_name;
    lower_name.reserve(name.size());
    for (char c : name) {
        lower_name.push_back(static_cast<char>(std::tolower(static_cast<unsigned char>(c))));
    }

    result.config_dir = (xdg_config.empty() ? (home / ".config") : xdg_config) / lower_name;
    result.cache_dir = (xdg_cache.empty() ? (home / ".cache") : xdg_cache) / lower_name;
    result.log_dir = (xdg_state.empty() ? (home / ".local" / "state") : xdg_state) / lower_name / "logs";
#endif

    std::error_code ec;
    std::filesystem::create_directories(result.config_dir, ec);
    std::filesystem::create_directories(result.cache_dir, ec);
    std::filesystem::create_directories(result.log_dir, ec);

    return result;
}

} // namespace fuchsia::platform
""",

    "src/core/log/logger.hpp": """#pragma once

#include <filesystem>
#include <memory>
#include <spdlog/spdlog.h>
#include <string>
#include <vector>

namespace fuchsia::log {

class Logger {
public:
    static void init(const std::filesystem::path& log_dir, size_t ring_buffer_lines = 512);
    static void shutdown();

    [[nodiscard]] static std::shared_ptr<spdlog::logger> get();
    [[nodiscard]] static std::vector<std::string> recent_entries(size_t limit = 200);
};

} // namespace fuchsia::log

#define FUCHSIA_LOG_TRACE(...) SPDLOG_LOGGER_TRACE(::fuchsia::log::Logger::get(), __VA_ARGS__)
#define FUCHSIA_LOG_DEBUG(...) SPDLOG_LOGGER_DEBUG(::fuchsia::log::Logger::get(), __VA_ARGS__)
#define FUCHSIA_LOG_INFO(...)  SPDLOG_LOGGER_INFO(::fuchsia::log::Logger::get(), __VA_ARGS__)
#define FUCHSIA_LOG_WARN(...)  SPDLOG_LOGGER_WARN(::fuchsia::log::Logger::get(), __VA_ARGS__)
#define FUCHSIA_LOG_ERROR(...) SPDLOG_LOGGER_ERROR(::fuchsia::log::Logger::get(), __VA_ARGS__)
""",

    "src/core/log/logger.cpp": """#include "core/log/logger.hpp"

#include <mutex>
#include <spdlog/sinks/ringbuffer_sink.h>
#include <spdlog/sinks/rotating_file_sink.h>
#include <spdlog/sinks/stdout_color_sinks.h>

namespace fuchsia::log {

namespace {
std::mutex g_log_mutex;
std::shared_ptr<spdlog::logger> g_logger;
std::shared_ptr<spdlog::sinks::ringbuffer_sink_mt> g_ring_sink;
} // namespace

void Logger::init(const std::filesystem::path& log_dir, size_t ring_buffer_lines) {
    std::lock_guard lock(g_log_mutex);
    if (g_logger) {
        return;
    }

    std::error_code ec;
    std::filesystem::create_directories(log_dir, ec);

    auto console_sink = std::make_shared<spdlog::sinks::stdout_color_sink_mt>();
    console_sink->set_pattern("[%H:%M:%S.%e] [%^%l%$] %v");

    const auto log_file = (log_dir / "fuchsia.log").string();
    auto file_sink = std::make_shared<spdlog::sinks::rotating_file_sink_mt>(
        log_file, 5 * 1024 * 1024, 3);
    file_sink->set_pattern("[%Y-%m-%d %H:%M:%S.%e] [%l] [thread %t] %v");

    g_ring_sink = std::make_shared<spdlog::sinks::ringbuffer_sink_mt>(ring_buffer_lines);
    g_ring_sink->set_pattern("[%H:%M:%S.%e] [%l] %v");

    std::vector<spdlog::sink_ptr> sinks{console_sink, file_sink, g_ring_sink};
    g_logger = std::make_shared<spdlog::logger>("fuchsia", sinks.begin(), sinks.end());
    g_logger->set_level(spdlog::level::debug);
    g_logger->flush_on(spdlog::level::warn);

    spdlog::set_default_logger(g_logger);
}

void Logger::shutdown() {
    std::lock_guard lock(g_log_mutex);
    if (g_logger) {
        g_logger->flush();
        spdlog::drop("fuchsia");
        g_logger.reset();
        g_ring_sink.reset();
    }
}

std::shared_ptr<spdlog::logger> Logger::get() {
    std::lock_guard lock(g_log_mutex);
    if (!g_logger) {
        g_logger = spdlog::stdout_color_mt("fuchsia_fallback");
    }
    return g_logger;
}

std::vector<std::string> Logger::recent_entries(size_t limit) {
    std::lock_guard lock(g_log_mutex);
    if (!g_ring_sink) {
        return {};
    }
    return g_ring_sink->last_formatted(limit);
}

} // namespace fuchsia::log
""",

    "src/core/async/main_thread_dispatcher.hpp": """#pragma once

#include <cstddef>
#include <functional>
#include <mutex>
#include <vector>

namespace fuchsia::async {

class MainThreadDispatcher {
public:
    using Task = std::function<void()>;

    void post(Task task);
    size_t drain();
    [[nodiscard]] size_t pending_count() const;

private:
    mutable std::mutex mutex_;
    std::vector<Task> queue_;
};

} // namespace fuchsia::async
""",

    "src/core/async/main_thread_dispatcher.cpp": """#include "core/async/main_thread_dispatcher.hpp"

namespace fuchsia::async {

void MainThreadDispatcher::post(Task task) {
    if (!task) {
        return;
    }
    std::lock_guard lock(mutex_);
    queue_.push_back(std::move(task));
}

size_t MainThreadDispatcher::drain() {
    std::vector<Task> batch;
    {
        std::lock_guard lock(mutex_);
        batch.swap(queue_);
    }

    for (auto& task : batch) {
        task();
    }
    return batch.size();
}

size_t MainThreadDispatcher::pending_count() const {
    std::lock_guard lock(mutex_);
    return queue_.size();
}

} // namespace fuchsia::async
""",

    "src/core/async/task_scheduler.hpp": """#pragma once

#include <atomic>
#include <condition_variable>
#include <cstddef>
#include <deque>
#include <functional>
#include <future>
#include <memory>
#include <mutex>
#include <stop_token>
#include <thread>
#include <type_traits>
#include <vector>

namespace fuchsia::async {

class TaskScheduler {
public:
    explicit TaskScheduler(size_t worker_count = 0);
    ~TaskScheduler();

    TaskScheduler(const TaskScheduler&) = delete;
    TaskScheduler& operator=(const TaskScheduler&) = delete;

    template <typename Fn>
    auto submit(Fn&& fn) -> std::future<std::invoke_result_t<Fn, std::stop_token>> {
        using ReturnT = std::invoke_result_t<Fn, std::stop_token>;
        auto task_ptr = std::make_shared<std::packaged_task<ReturnT(std::stop_token)>>(
            std::forward<Fn>(fn));
        std::future<ReturnT> future = task_ptr->get_future();

        enqueue([task_ptr](std::stop_token token) {
            (*task_ptr)(token);
        });

        return future;
    }

    void request_stop();
    [[nodiscard]] size_t worker_count() const noexcept { return workers_.size(); }
    [[nodiscard]] size_t active_tasks() const noexcept { return active_tasks_.load(std::memory_order_relaxed); }
    [[nodiscard]] size_t queued_tasks() const;

private:
    using Job = std::function<void(std::stop_token)>;
    void enqueue(Job job);
    void worker_loop(std::stop_token token);

    mutable std::mutex mutex_;
    std::condition_variable_any cv_;
    std::deque<Job> queue_;
    std::vector<std::jthread> workers_;
    std::atomic<size_t> active_tasks_{0};
};

} // namespace fuchsia::async
""",

    "src/core/async/task_scheduler.cpp": """#include "core/async/task_scheduler.hpp"

#include <algorithm>

namespace fuchsia::async {

TaskScheduler::TaskScheduler(size_t worker_count) {
    if (worker_count == 0) {
        const unsigned hw = std::thread::hardware_concurrency();
        worker_count = std::max<size_t>(2, hw > 2 ? hw - 2 : 2);
    }

    workers_.reserve(worker_count);
    for (size_t i = 0; i < worker_count; ++i) {
        workers_.emplace_back([this](std::stop_token token) {
            worker_loop(token);
        });
    }
}

TaskScheduler::~TaskScheduler() {
    request_stop();
}

void TaskScheduler::request_stop() {
    for (auto& worker : workers_) {
        worker.request_stop();
    }
    cv_.notify_all();
}

size_t TaskScheduler::queued_tasks() const {
    std::lock_guard lock(mutex_);
    return queue_.size();
}

void TaskScheduler::enqueue(Job job) {
    {
        std::lock_guard lock(mutex_);
        queue_.push_back(std::move(job));
    }
    cv_.notify_one();
}

void TaskScheduler::worker_loop(std::stop_token token) {
    while (!token.stop_requested()) {
        Job job;
        {
            std::unique_lock lock(mutex_);
            cv_.wait(lock, token, [this] { return !queue_.empty(); });
            if (token.stop_requested() && queue_.empty()) {
                return;
            }
            if (queue_.empty()) {
                continue;
            }
            job = std::move(queue_.front());
            queue_.pop_front();
        }

        active_tasks_.fetch_add(1, std::memory_order_relaxed);
        job(token);
        active_tasks_.fetch_sub(1, std::memory_order_relaxed);
    }
}

} // namespace fuchsia::async
""",

    "src/core/events/event_bus.hpp": """#pragma once

#include <algorithm>
#include <cstdint>
#include <functional>
#include <mutex>
#include <typeindex>
#include <unordered_map>
#include <vector>

namespace fuchsia::events {

using SubscriptionId = uint64_t;

class EventBus {
public:
    template <typename EventT>
    SubscriptionId subscribe(std::function<void(const EventT&)> handler) {
        std::lock_guard lock(mutex_);
        const SubscriptionId id = ++next_id_;
        auto& list = subscribers_[std::type_index(typeid(EventT))];
        list.push_back(Entry{
            id,
            [fn = std::move(handler)](const void* raw_event) {
                fn(*static_cast<const EventT*>(raw_event));
            }
        });
        return id;
    }

    template <typename EventT>
    bool unsubscribe(SubscriptionId id) {
        std::lock_guard lock(mutex_);
        auto it = subscribers_.find(std::type_index(typeid(EventT)));
        if (it == subscribers_.end()) {
            return false;
        }
        auto& list = it->second;
        const size_t before = list.size();
        list.erase(
            std::remove_if(list.begin(), list.end(), [id](const Entry& e) { return e.id == id; }),
            list.end());
        return list.size() != before;
    }

    template <typename EventT>
    void publish(const EventT& event) const {
        std::vector<std::function<void(const void*)>> snapshot;
        {
            std::lock_guard lock(mutex_);
            auto it = subscribers_.find(std::type_index(typeid(EventT)));
            if (it == subscribers_.end()) {
                return;
            }
            snapshot.reserve(it->second.size());
            for (const auto& entry : it->second) {
                snapshot.push_back(entry.callback);
            }
        }

        for (const auto& cb : snapshot) {
            cb(&event);
        }
    }

private:
    struct Entry {
        SubscriptionId id;
        std::function<void(const void*)> callback;
    };

    mutable std::mutex mutex_;
    SubscriptionId next_id_{0};
    std::unordered_map<std::type_index, std::vector<Entry>> subscribers_;
};

} // namespace fuchsia::events
""",

    "src/core/commands/command_registry.hpp": """#pragma once

#include <functional>
#include <mutex>
#include <string>
#include <string_view>
#include <unordered_map>
#include <vector>

namespace fuchsia::commands {

struct CommandSpec {
    std::string id;
    std::string title;
    std::string category;
    std::string default_shortcut;
    std::function<void()> execute;
    std::function<bool()> is_enabled;
};

class CommandRegistry {
public:
    bool register_command(CommandSpec spec);
    bool unregister_command(std::string_view id);
    bool execute(std::string_view id) const;

    [[nodiscard]] bool contains(std::string_view id) const;
    [[nodiscard]] std::vector<CommandSpec> list_all() const;

private:
    mutable std::mutex mutex_;
    std::unordered_map<std::string, CommandSpec> commands_;
};

} // namespace fuchsia::commands
""",

    "src/core/commands/command_registry.cpp": """#include "core/commands/command_registry.hpp"

#include <algorithm>

namespace fuchsia::commands {

bool CommandRegistry::register_command(CommandSpec spec) {
    if (spec.id.empty() || !spec.execute) {
        return false;
    }
    std::lock_guard lock(mutex_);
    commands_[spec.id] = std::move(spec);
    return true;
}

bool CommandRegistry::unregister_command(std::string_view id) {
    std::lock_guard lock(mutex_);
    return commands_.erase(std::string(id)) > 0;
}

bool CommandRegistry::execute(std::string_view id) const {
    std::function<void()> fn;
    std::function<bool()> enabled;
    {
        std::lock_guard lock(mutex_);
        auto it = commands_.find(std::string(id));
        if (it == commands_.end()) {
            return false;
        }
        fn = it->second.execute;
        enabled = it->second.is_enabled;
    }

    if (enabled && !enabled()) {
        return false;
    }
    fn();
    return true;
}

bool CommandRegistry::contains(std::string_view id) const {
    std::lock_guard lock(mutex_);
    return commands_.contains(std::string(id));
}

std::vector<CommandSpec> CommandRegistry::list_all() const {
    std::lock_guard lock(mutex_);
    std::vector<CommandSpec> result;
    result.reserve(commands_.size());
    for (const auto& [_, spec] : commands_) {
        result.push_back(spec);
    }
    std::sort(result.begin(), result.end(), [](const CommandSpec& a, const CommandSpec& b) {
        return a.id < b.id;
    });
    return result;
}

} // namespace fuchsia::commands
""",

    "src/core/config/config_manager.hpp": """#pragma once

#include <filesystem>
#include <mutex>
#include <nlohmann/json.hpp>
#include <string_view>

namespace fuchsia::config {

class ConfigManager {
public:
    explicit ConfigManager(std::filesystem::path file_path);

    bool load();
    bool save() const;

    template <typename T>
    [[nodiscard]] T get(std::string_view key, const T& fallback) const {
        std::lock_guard lock(mutex_);
        const std::string k(key);
        if (!data_.contains(k)) {
            return fallback;
        }
        try {
            return data_.at(k).get<T>();
        } catch (...) {
            return fallback;
        }
    }

    template <typename T>
    void set(std::string_view key, const T& value) {
        std::lock_guard lock(mutex_);
        data_[std::string(key)] = value;
    }

    [[nodiscard]] const std::filesystem::path& path() const noexcept { return file_path_; }

private:
    std::filesystem::path file_path_;
    mutable std::mutex mutex_;
    nlohmann::json data_;
};

} // namespace fuchsia::config
""",

    "src/core/config/config_manager.cpp": """#include "core/config/config_manager.hpp"

#include <fstream>
#include <system_error>

namespace fuchsia::config {

ConfigManager::ConfigManager(std::filesystem::path file_path)
    : file_path_(std::move(file_path)), data_(nlohmann::json::object()) {}

bool ConfigManager::load() {
    std::lock_guard lock(mutex_);
    std::error_code ec;
    if (!std::filesystem::exists(file_path_, ec)) {
        data_ = nlohmann::json::object();
        return true;
    }

    std::ifstream in(file_path_);
    if (!in.is_open()) {
        return false;
    }

    try {
        nlohmann::json parsed;
        in >> parsed;
        if (!parsed.is_object()) {
            return false;
        }
        data_ = std::move(parsed);
        return true;
    } catch (...) {
        return false;
    }
}

bool ConfigManager::save() const {
    std::lock_guard lock(mutex_);
    std::error_code ec;
    if (file_path_.has_parent_path()) {
        std::filesystem::create_directories(file_path_.parent_path(), ec);
    }

    const auto tmp_path = std::filesystem::path(file_path_.string() + ".tmp");
    {
        std::ofstream out(tmp_path, std::ios::trunc);
        if (!out.is_open()) {
            return false;
        }
        out << data_.dump(2) << '\\n';
        out.flush();
        if (!out.good()) {
            return false;
        }
    }

    std::filesystem::rename(tmp_path, file_path_, ec);
    if (ec) {
        std::filesystem::remove(tmp_path, ec);
        return false;
    }
    return true;
}

} // namespace fuchsia::config
""",

    "tests/core/test_event_bus.cpp": """#include "core/events/event_bus.hpp"
#include <gtest/gtest.h>
#include <string>

namespace {
struct TestEvent {
    int value{0};
    std::string tag;
};
} // namespace

TEST(EventBusTest, PublishAndUnsubscribe) {
    fuchsia::events::EventBus bus;
    int received_sum = 0;

    auto id1 = bus.subscribe<TestEvent>([&](const TestEvent& e) {
        received_sum += e.value;
    });
    auto id2 = bus.subscribe<TestEvent>([&](const TestEvent& e) {
        received_sum += e.value * 10;
    });

    bus.publish(TestEvent{3, "first"});
    EXPECT_EQ(received_sum, 33);

    EXPECT_TRUE(bus.unsubscribe<TestEvent>(id1));
    EXPECT_FALSE(bus.unsubscribe<TestEvent>(id1));

    bus.publish(TestEvent{2, "second"});
    EXPECT_EQ(received_sum, 53);

    EXPECT_TRUE(bus.unsubscribe<TestEvent>(id2));
}
""",

    "tests/core/test_command_registry.cpp": """#include "core/commands/command_registry.hpp"
#include <gtest/gtest.h>

TEST(CommandRegistryTest, RegisterExecuteAndConditionalEnable) {
    fuchsia::commands::CommandRegistry registry;
    int counter = 0;
    bool enabled = true;

    EXPECT_TRUE(registry.register_command({
        .id = "test.increment",
        .title = "Increment Counter",
        .category = "Test",
        .default_shortcut = "Cmd+I",
        .execute = [&] { ++counter; },
        .is_enabled = [&] { return enabled; }
    }));

    EXPECT_TRUE(registry.contains("test.increment"));
    EXPECT_TRUE(registry.execute("test.increment"));
    EXPECT_EQ(counter, 1);

    enabled = false;
    EXPECT_FALSE(registry.execute("test.increment"));
    EXPECT_EQ(counter, 1);

    EXPECT_TRUE(registry.unregister_command("test.increment"));
    EXPECT_FALSE(registry.contains("test.increment"));
}
""",

    "tests/core/test_async.cpp": """#include "core/async/main_thread_dispatcher.hpp"
#include "core/async/task_scheduler.hpp"
#include <atomic>
#include <gtest/gtest.h>

TEST(AsyncTest, DispatcherAndSchedulerRoundTrip) {
    fuchsia::async::MainThreadDispatcher dispatcher;
    fuchsia::async::TaskScheduler scheduler(2);
    std::atomic<int> main_thread_value{0};

    auto future = scheduler.submit([&](std::stop_token) -> int {
        dispatcher.post([&] {
            main_thread_value.store(42);
        });
        return 7;
    });

    EXPECT_EQ(future.get(), 7);
    EXPECT_EQ(dispatcher.pending_count(), 1u);
    EXPECT_EQ(dispatcher.drain(), 1u);
    EXPECT_EQ(main_thread_value.load(), 42);
}
""",

    "tests/core/test_config_manager.cpp": """#include "core/config/config_manager.hpp"
#include <filesystem>
#include <gtest/gtest.h>

TEST(ConfigManagerTest, AtomicSaveAndReload) {
    const auto temp_cfg = std::filesystem::temp_directory_path() / "fuchsia_test_settings.json";
    std::error_code ec;
    std::filesystem::remove(temp_cfg, ec);

    {
        fuchsia::config::ConfigManager writer(temp_cfg);
        writer.set<std::string>("theme", "fuchsia-dark");
        writer.set<int>("font_size", 15);
        ASSERT_TRUE(writer.save());
    }

    {
        fuchsia::config::ConfigManager reader(temp_cfg);
        ASSERT_TRUE(reader.load());
        EXPECT_EQ(reader.get<std::string>("theme", "default"), "fuchsia-dark");
        EXPECT_EQ(reader.get<int>("font_size", 12), 15);
        EXPECT_EQ(reader.get<bool>("missing_flag", true), true);
    }

    std::filesystem::remove(temp_cfg, ec);
}
"""
}

for rel_path, content in files.items():
    p = Path(rel_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    print(f"Wrote {rel_path}")

print(f"Successfully generated {len(files)} files.")
PYEOF