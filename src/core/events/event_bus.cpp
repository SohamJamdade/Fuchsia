#pragma once

#include <algorithm>
#include <cstdint>
#include <functional>
#include <mutex>
#include <typeindex>
#include <unordered_map>
#include <utility>
#include <vector>

namespace fuchsia::events {

using SubscriptionId = std::uint64_t;

class EventBus {
public:
    template<typename EventT>
    SubscriptionId subscribe(std::function<void(const EventT&)> handler) {
        std::lock_guard<std::mutex> lock(mutex_);
        const SubscriptionId id = ++next_id_;
        auto& list = subscribers_[std::type_index(typeid(EventT))];
        list.push_back(Entry{
            id,
            [fn = std::move(handler)](const void* raw_event) {
                fn(*static_cast<const EventT*>(raw_event));
            }
        });
        return id;
    }

    template<typename EventT>
    void publish(const EventT& event) {
        std::vector<std::function<void(const void*)>> handlers;
        {
            std::lock_guard<std::mutex> lock(mutex_);
            auto found = subscribers_.find(std::type_index(typeid(EventT)));
            if (found == subscribers_.end()) {
                return;
            }

            handlers.reserve(found->second.size());
            for (const Entry& entry : found->second) {
                handlers.push_back(entry.handler);
            }
        }

        for (const auto& handler : handlers) {
            handler(&event);
        }
    }

    void unsubscribe(SubscriptionId id) {
        std::lock_guard<std::mutex> lock(mutex_);
        for (auto& [type, list] : subscribers_) {
            list.erase(
                std::remove_if(list.begin(), list.end(),
                    [id](const Entry& entry) { return entry.id == id; }),
                list.end());
        }
    }

private:
    struct Entry {
        SubscriptionId id;
        std::function<void(const void*)> handler;
    };

    std::mutex mutex_;
    SubscriptionId next_id_ = 0;
    std::unordered_map<std::type_index, std::vector<Entry>> subscribers_;
};

} // namespace fuchsia::events
