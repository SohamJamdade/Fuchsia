#include "core/log/logger.hpp"

#include <mutex>
#include <spdlog/sinks/ringbuffer_sink.h>
#include <spdlog/sinks/rotating_file_sink.h>
#include <spdlog/sinks/stdout_color_sinks.h>

namespace fuchsia {
namespace log {

namespace {
std::mutex g_log_mutex;
std::shared_ptr<spdlog::logger> g_logger;
std::shared_ptr<spdlog::sinks::ringbuffer_sink_mt> g_ring_sink;
} // namespace

void Logger::init(const std::filesystem::path& log_dir, std::size_t ring_buffer_lines) {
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

std::vector<std::string> Logger::recent_entries(std::size_t limit) {
    std::lock_guard lock(g_log_mutex);
    if (!g_ring_sink) {
        return {};
    }
    return g_ring_sink->last_formatted(limit);
}

} // namespace log
} // namespace fuchsia
