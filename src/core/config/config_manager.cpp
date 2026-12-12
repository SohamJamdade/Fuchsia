#include "core/config/config_manager.hpp"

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
        out << data_.dump(2) << '\n';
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
