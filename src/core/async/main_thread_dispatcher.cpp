#include "core/async/main_thread_dispatcher.hpp"

namespace fuchsia::async {

void MainThreadDispatcher::post(Task task) {
    if (!task) {
        return;
    }
    std::lock_guard lock(mutex_);
    queue_.push_back(std::move(task));
}

size_t MainThreadDispatcher::drain() {
    std::vector<Task> batch;
    {
        std::lock_guard lock(mutex_);
        batch.swap(queue_);
    }

    for (auto& task : batch) {
        task();
    }
    return batch.size();
}

size_t MainThreadDispatcher::pending_count() const {
    std::lock_guard lock(mutex_);
    return queue_.size();
}

} // namespace fuchsia::async
