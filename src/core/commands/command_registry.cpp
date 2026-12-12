#include "core/commands/command_registry.hpp"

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
