# C/C++: ownership review and sanitizer triage

- At each boundary label the pointer/reference/view as owning or borrowed,
  name its lifetime owner, and identify which operation may invalidate it.
  In C++ use RAII for a resource and use move-only ownership where no sharing
  is required. A span/string_view carries no lifetime extension; a container
  growth or destroyed owner can invalidate a view.
- In C, document allocation/free pairing and who owns each error path. When
  resizing, preserve the original owner until successful allocation; check
  count-times-element-size and explicit nonzero size before resizing.
- Separate storage, object lifetime, initialization, alignment, and integer
  representation in the review. A pointer in bounds is not enough to
  assume the pointee is initialized or currently alive. Reject unchecked
  conversion of a signed count into a larger unsigned range.
- ASan checks relevant executed accesses and allocation lifetime. UBSan
  checks selected undefined operations. TSan is a separate configuration,
  not a proof that exercised schedules cover all interleavings. Reproduce
  using a matching symbolized build, identify the first report and test the
  invariant again after repair. No report is not proof of memory safety.

The scratch C++17 fixture is a safe ownership example, not a deliberately
invalid access. With Clang and sanitizer runtimes already installed, build
and run a local copy with `clang++ -std=c++17 -g -O1 -fno-omit-frame-pointer
-fsanitize=address,undefined owned_projection.cpp -o owned_projection`.
The fixture uses unconditional runtime checks even with `NDEBUG`; successful execution prints `owned projection checks passed` after both checks. This is completion evidence for this local fixture, not a sanitizer or memory-safety proof.
Use the supported target flags and the actual project's build for evidence
about production code. Never apply sanitizer instrumentation directly to
production or replace the target's normal build/test configuration.
