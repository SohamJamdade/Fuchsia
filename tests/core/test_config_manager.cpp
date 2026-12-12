#include "core/config/config_manager.hpp"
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
