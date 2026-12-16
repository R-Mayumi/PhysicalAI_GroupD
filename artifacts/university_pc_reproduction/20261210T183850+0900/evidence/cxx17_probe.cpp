#include <optional>
#include <type_traits>
static_assert(__cplusplus >= 201703L);
int main() { std::optional<int> n=17; return *n==17 ? 0 : 1; }
