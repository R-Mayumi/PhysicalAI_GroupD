#include <chrono>
#include <fstream>
#include <string>
#include <sys/timex.h>
#include <thread>
#include <time.h>

using namespace std::chrono;
static long long clock_ns(clockid_t id) {
  timespec ts{};
  if (clock_gettime(id, &ts)) return -1;
  return ts.tv_sec * 1000000000LL + ts.tv_nsec;
}

template<class Clock>
void measure(const std::string& path, steady_clock::time_point end) {
  std::ofstream log(path);
  log << "monotonic_ns,realtime_ns,monotonic_raw_ns,timex_return,tick_us,freq_ppm,status\n";
  auto next = Clock::now();
  while (steady_clock::now() < end) {
    next += milliseconds(10);
    std::this_thread::sleep_until(next);
    auto measured = steady_clock::now();
    if (measured >= end) break;
    struct timex state{};
    // modes=0 queries the discipline without adjusting any clock.
    int rc = adjtimex(&state);
    auto mon = clock_ns(CLOCK_MONOTONIC);
    auto wall = clock_ns(CLOCK_REALTIME);
    auto raw = clock_ns(CLOCK_MONOTONIC_RAW);
    log << mon << ',' << wall << ',' << raw << ',' << rc << ',' << state.tick
        << ',' << state.freq / 65536.0 << ',' << state.status << '\n';
  }
}
int main(int argc, char** argv) {
  if (argc != 3) return 2;
  auto end = steady_clock::now() + seconds(70);
  std::thread real(measure<system_clock>, argv[1], end);
  std::thread steady(measure<steady_clock>, argv[2], end);
  real.join();
  steady.join();
}
