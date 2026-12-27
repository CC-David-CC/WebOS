#pragma once
#include <algorithm>
#include "strata/core/conversation_cache.hpp"

namespace webos_meter {
// Used after a successful parked snapshot restore. A device tag may have
// expired or supplied the transfer, so its presence proves neither tier.
inline const char* parked_source(const strata::core::SavedConversation& image) {
    const auto host_only = [](const auto& part) {
        return !part.kv.empty() && std::all_of(part.kv.begin(), part.kv.end(),
            [](const auto& layer) { return layer.dev_tag == 0 && !layer.pending; });
    };
    if (!host_only(image)) return "unknown";
    for (const auto& part : image.stage_images)
        if (!part.stage_images.empty() || !host_only(part)) return "unknown";
    return "host_ram";
}
}
