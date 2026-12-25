#include <iostream>
#include <string>
#include <string_view>

std::string project_prefix(std::string_view source) {
    return std::string(source.substr(0, 3));
}

int main() {
    std::string owner = "abcdef";
    const auto prefix = project_prefix(owner);
    owner.assign(1000, 'q');
    if (prefix != "abc") {
        std::cerr << "prefix did not survive owner mutation\n";
        return 1;
    }
    if (project_prefix("") != "") {
        std::cerr << "empty projection was not empty\n";
        return 1;
    }
    std::cout << "owned projection checks passed\n";
    return 0;
}
