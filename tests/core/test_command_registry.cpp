#include "core/commands/command_registry.hpp"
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
