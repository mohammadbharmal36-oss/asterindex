#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace asterindex {
using DocumentId = std::int64_t;

struct Document {
    std::string title;
    std::string content;
    std::vector<std::string> headings;
};
} // namespace asterindex
