#include "core/async/main_thread_dispatcher.hpp"
#include "core/async/task_scheduler.hpp"
#include <atomic>
#include <gtest/gtest.h>

TEST(AsyncTest, DispatcherAndSchedulerRoundTrip) {
    fuchsia::async::MainThreadDispatcher dispatcher;
    fuchsia::async::TaskScheduler scheduler(2);
    std::atomic<int> main_thread_value{0};

    auto future = scheduler.submit([&](std::stop_token) -> int {
        dispatcher.post([&] {
            main_thread_value.store(42);
        });
        return 7;
    });

    EXPECT_EQ(future.get(), 7);
    EXPECT_EQ(dispatcher.pending_count(), 1u);
    EXPECT_EQ(dispatcher.drain(), 1u);
    EXPECT_EQ(main_thread_value.load(), 42);
}
