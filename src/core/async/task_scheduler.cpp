#include "core/async/task_scheduler.hpp"

#include <algorithm>

namespace fuchsia::async {

TaskScheduler::TaskScheduler(size_t worker_count) {
    if (worker_count == 0) {
        const unsigned hw = std::thread::hardware_concurrency();
        worker_count = std::max<size_t>(2, hw > 2 ? hw - 2 : 2);
    }

    workers_.reserve(worker_count);
    for (size_t i = 0; i < worker_count; ++i) {
        workers_.emplace_back([this](std::stop_token token) {
            worker_loop(token);
        });
    }
}

TaskScheduler::~TaskScheduler() {
    request_stop();
}

void TaskScheduler::request_stop() {
    for (auto& worker : workers_) {
        worker.request_stop();
    }
    cv_.notify_all();
}

size_t TaskScheduler::queued_tasks() const {
    std::lock_guard lock(mutex_);
    return queue_.size();
}

void TaskScheduler::enqueue(Job job) {
    {
        std::lock_guard lock(mutex_);
        queue_.push_back(std::move(job));
    }
    cv_.notify_one();
}

void TaskScheduler::worker_loop(std::stop_token token) {
    while (!token.stop_requested()) {
        Job job;
        {
            std::unique_lock lock(mutex_);
            cv_.wait(lock, token, [this] { return !queue_.empty(); });
            if (token.stop_requested() && queue_.empty()) {
                return;
            }
            if (queue_.empty()) {
                continue;
            }
            job = std::move(queue_.front());
            queue_.pop_front();
        }

        active_tasks_.fetch_add(1, std::memory_order_relaxed);
        job(token);
        active_tasks_.fetch_sub(1, std::memory_order_relaxed);
    }
}

} // namespace fuchsia::async
