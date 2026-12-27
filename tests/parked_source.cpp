#include "parked_source.hpp"
#include <cassert>
#include <string_view>

int main() {
    strata::core::SavedConversation image;
    auto source = [&] { return std::string_view(webos_meter::parked_source(image)); };
    assert(source() == "unknown");
    image.kv.resize(3);
    assert(source() == "host_ram");
    image.stage_images.resize(2);
    assert(source() == "unknown");
    for (auto& part : image.stage_images) part.kv.resize(2);
    assert(source() == "host_ram");
    for (auto* part : {&image, &image.stage_images[0], &image.stage_images[1]}) {
        part->kv.back().dev_tag = 9;
        assert(source() == "unknown");
        part->kv.back().dev_tag = 0;
        part->kv.front().pending = std::make_shared<int>(1);
        assert(source() == "unknown");
        part->kv.front().pending.reset();
    }
    image.stage_images.back().stage_images.resize(1);
    assert(source() == "unknown");
}
