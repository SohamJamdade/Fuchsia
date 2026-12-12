#include "core/events/event_bus.hpp"
#include <gtest/gtest.h>
#include <string>

namespace {
struct TestEvent {
    int value{0};
    std::string tag;
};
} // namespace

TEST(EventBusTest, PublishAndUnsubscribe) {
    fuchsia::events::EventBus bus;
    int received_sum = 0;

    auto id1 = bus.subscribe<TestEvent>([&](const TestEvent& e) {
        received_sum += e.value;
    });
    auto id2 = bus.subscribe<TestEvent>([&](const TestEvent& e) {
        received_sum += e.value * 10;
    });

    bus.publish(TestEvent{3, "first"});
    EXPECT_EQ(received_sum, 33);

    EXPECT_TRUE(bus.unsubscribe<TestEvent>(id1));
    EXPECT_FALSE(bus.unsubscribe<TestEvent>(id1));

    bus.publish(TestEvent{2, "second"});
    EXPECT_EQ(received_sum, 53);

    EXPECT_TRUE(bus.unsubscribe<TestEvent>(id2));
}
