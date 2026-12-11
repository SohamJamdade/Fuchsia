cmake_minimum_required(VERSION 3.25)

project(fuchsia
    VERSION 0.1.0
    DESCRIPTION "Fuchsia IDE - Native AI-Native Development Environment"
    LANGUAGES CXX
)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

option(FUCHSIA_BUILD_TESTS "Build unit test suite" ON)
option(FUCHSIA_ENABLE_SANITIZERS "Enable ASan and UBSan on supported compilers" OFF)

include(cmake/CompilerOptions.cmake)

find_package(SDL3 CONFIG REQUIRED)
find_package(imgui CONFIG REQUIRED)
find_package(nlohmann_json CONFIG REQUIRED)
find_package(spdlog CONFIG REQUIRED)
find_package(unofficial-sqlite3 CONFIG REQUIRED)
find_package(OpenGL REQUIRED)

add_library(fuchsia_core STATIC
    src/core/platform/paths.cpp
    src/core/log/logger.cpp
    src/core/async/main_thread_dispatcher.cpp
    src/core/async/task_scheduler.cpp
    src/core/commands/command_registry.cpp
    src/core/config/config_manager.cpp
)

target_include_directories(fuchsia_core PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}/src
)

target_link_libraries(fuchsia_core PUBLIC
    nlohmann_json::nlohmann_json
    spdlog::spdlog
    unofficial::sqlite3::sqlite3
)

fuchsia_configure_target(fuchsia_core)

if(FUCHSIA_BUILD_TESTS)
    enable_testing()
    find_package(GTest CONFIG REQUIRED)

    add_executable(fuchsia_tests
        tests/core/test_event_bus.cpp
        tests/core/test_command_registry.cpp
        tests/core/test_async.cpp
        tests/core/test_config_manager.cpp
    )

    target_link_libraries(fuchsia_tests PRIVATE
        fuchsia_core
        GTest::gtest_main
    )

    fuchsia_configure_target(fuchsia_tests)

    include(GoogleTest)
    gtest_discover_tests(fuchsia_tests)
endif()