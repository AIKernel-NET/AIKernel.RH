cmake_minimum_required(VERSION 3.20)

project(AIKernel_RH C)

add_library(AIKernel_RH SHARED
    aikernel_rh.c
    aikernel_rh.h)

target_compile_definitions(AIKernel_RH PRIVATE AIKERNEL_RH_BUILD)
target_compile_features(AIKernel_RH PRIVATE c_std_11)

if(NOT MSVC)
    target_compile_options(AIKernel_RH PRIVATE -fvisibility=hidden)
endif()

option(AIKERNEL_RH_BUILD_DIFFERENTIAL_TESTS "Compare the C ABI with the Lean definitions" OFF)
if(AIKERNEL_RH_BUILD_DIFFERENTIAL_TESTS)
    enable_testing()
    find_package(Python3 3.9 REQUIRED COMPONENTS Interpreter)
    find_program(LAKE_EXECUTABLE lake REQUIRED)
    find_program(LEANC_EXECUTABLE leanc REQUIRED)
    get_filename_component(RH_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../.." ABSOLUTE)
    add_custom_target(rh2_lean_reference ALL
        # Compile with Lean's C toolchain and headers, not the host C ABI's CRT.
        COMMAND "${CMAKE_COMMAND}" -E make_directory "${RH_ROOT}/lean/.lake/build/rh2"
        COMMAND "${LEANC_EXECUTABLE}" -c "${RH_ROOT}/tests/native_lean/reference_guard.c"
            -o "${RH_ROOT}/lean/.lake/build/rh2/reference_guard.o"
        # Lake does not track raw objects in moreLinkArgs. Relink this test-only
        # executable on each native test build so guard edits cannot stay cached.
        COMMAND "${CMAKE_COMMAND}" -E rm -f "${RH_ROOT}/lean/.lake/build/bin/rh2_reference${CMAKE_EXECUTABLE_SUFFIX}"
        COMMAND "${LAKE_EXECUTABLE}" build rh2_reference
        WORKING_DIRECTORY "${RH_ROOT}/lean"
        COMMENT "Building the independent Lean reference executable"
        VERBATIM)
    add_library(AIKernel_RH_DifferentialFault SHARED "${RH_ROOT}/tests/native_lean/faulty_native.c")
    target_compile_definitions(AIKernel_RH_DifferentialFault PRIVATE AIKERNEL_RH_BUILD)
    target_compile_features(AIKernel_RH_DifferentialFault PRIVATE c_std_11)
    if(NOT MSVC)
        target_compile_options(AIKernel_RH_DifferentialFault PRIVATE -fvisibility=hidden)
    endif()
    add_test(NAME native_lean_differential
        COMMAND "${Python3_EXECUTABLE}" -B "${RH_ROOT}/tests/native_lean/compare.py"
            --library "$<TARGET_FILE:AIKernel_RH>"
            --negative-library "$<TARGET_FILE:AIKernel_RH_DifferentialFault>"
            --reference "${RH_ROOT}/lean/.lake/build/bin/rh2_reference${CMAKE_EXECUTABLE_SUFFIX}"
            --artifacts "${CMAKE_CURRENT_BINARY_DIR}/rh2-artifacts")
    set_tests_properties(native_lean_differential PROPERTIES TIMEOUT 1800)
endif()
