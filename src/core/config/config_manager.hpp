#pragma once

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
