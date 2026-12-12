#pragma once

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
