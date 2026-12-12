#pragma once

#include <atomic>
#include <condition_variable>
#include <cstddef>
#include <deque>
#include <functional>
#include <future>
#include <memory>
#include <mutex>
#include <stop_token>
#include <thread>
#include <type_traits>
#include <vector>

namespace fuchsia::async {

class TaskScheduler {
public:
    explicit TaskScheduler(size_t worker_count = 0);
    ~TaskScheduler();

    TaskScheduler(const TaskScheduler&) = delete;
    TaskScheduler& operator=(const TaskScheduler&) = delete;

    template <typename Fn>
    auto submit(Fn&& fn) -> std::future<std::invoke_result_t<Fn, std::stop_token>> {
        using ReturnT = std::invoke_result_t<Fn, std::stop_token>;
        auto task_ptr = std::make_shared<std::packaged_task<ReturnT(std::stop_token)>>(
            std::forward<Fn>(fn));
        std::future<ReturnT> future = task_ptr->get_future();

        enqueue([task_ptr](std::stop_token token) {
            (*task_ptr)(token);
        });

        return future;
    }

    void request_stop();
    [[nodiscard]] size_t worker_count() const noexcept { return workers_.size(); }
    [[nodiscard]] size_t active_tasks() const noexcept { return active_tasks_.load(std::memory_order_relaxed); }
    [[nodiscard]] size_t queued_tasks() const;

private:
    using Job = std::function<void(std::stop_token)>;
    void enqueue(Job job);
    void worker_loop(std::stop_token token);

    mutable std::mutex mutex_;
    std::condition_variable_any cv_;
    std::deque<Job> queue_;
    std::vector<std::jthread> workers_;
    std::atomic<size_t> active_tasks_{0};
};

} // namespace fuchsia::async
