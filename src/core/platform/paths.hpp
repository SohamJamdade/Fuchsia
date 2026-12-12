#pragma once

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
