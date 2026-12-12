#pragma once

#include <algorithm>
#include <cstdint>
#include <functional>
#include <mutex>
#include <typeindex>
#include <unordered_map>
#include <vector>

namespace fuchsia::events {

using SubscriptionId = uint64_t;

class EventBus {
public:
    template <typename EventT>
    SubscriptionId subscribe(std::function<void(const EventT&)> handler) {
        std::lock_guard lock(mutex_);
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

    template <typename EventT>
    bool unsubscribe(SubscriptionId id) {
        std::lock_guard lock(mutex_);
        auto it = subscribers_.find(std::type_index(typeid(EventT)));
        if (it == subscribers_.end()) {
            return false;
        }
        auto& list = it->second;
        const size_t before = list.size();
        list.erase(
            std::remove_if(list.begin(), list.end(), [id](const Entry& e) { return e.id == id; }),
            list.end());
        return list.size() != before;
    }

    template <typename EventT>
    void publish(const EventT& event) const {
        std::vector<std::function<void(const void*)>> snapshot;
        {
            std::lock_guard lock(mutex_);
            auto it = subscribers_.find(std::type_index(typeid(EventT)));
            if (it == subscribers_.end()) {
                return;
            }
            snapshot.reserve(it->second.size());
            for (const auto& entry : it->second) {
                snapshot.push_back(entry.callback);
            }
        }

        for (const auto& cb : snapshot) {
            cb(&event);
        }
    }

private:
    struct Entry {
        SubscriptionId id;
        std::function<void(const void*)> callback;
    };

    mutable std::mutex mutex_;
    SubscriptionId next_id_{0};
    std::unordered_map<std::type_index, std::vector<Entry>> subscribers_;
};

} // namespace fuchsia::events
