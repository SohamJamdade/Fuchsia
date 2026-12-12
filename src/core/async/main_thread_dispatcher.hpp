#pragma once

#include <cstddef>
#include <functional>
#include <mutex>
#include <vector>

namespace fuchsia::async {

class MainThreadDispatcher {
public:
    using Task = std::function<void()>;

    void post(Task task);
    size_t drain();
    [[nodiscard]] size_t pending_count() const;

private:
    mutable std::mutex mutex_;
    std::vector<Task> queue_;
};

} // namespace fuchsia::async
