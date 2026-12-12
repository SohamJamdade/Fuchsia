#include "core/platform/paths.hpp"

#include <cctype>
#include <cstdlib>

namespace fuchsia::platform {

namespace {

[[nodiscard]] std::filesystem::path get_env_path(const char* var_name) {
    if (const char* val = std::getenv(var_name); val != nullptr && *val != '\0') {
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
