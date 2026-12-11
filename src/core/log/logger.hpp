#pragma once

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