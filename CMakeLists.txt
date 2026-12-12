cmake_minimum_required(VERSION 3.25)

project(fuchsia
    VERSION 0.1.0
    LANGUAGES CXX
)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

find_package(SDL3 CONFIG REQUIRED)
find_package(imgui CONFIG REQUIRED)
find_package(nlohmann_json CONFIG REQUIRED)
find_package(spdlog CONFIG REQUIRED)
find_package(unofficial-sqlite3 CONFIG REQUIRED)
find_package(OpenGL REQUIRED)

add_executable(fuchsia
    src/main.cpp
)

target_include_directories(fuchsia PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/src
)

target_link_libraries(fuchsia PRIVATE
    SDL3::SDL3
    imgui::imgui
    nlohmann_json::nlohmann_json
    spdlog::spdlog
    unofficial::sqlite3::sqlite3
    OpenGL::GL
)

if(MSVC)
    target_compile_options(fuchsia PRIVATE /W4 /permissive-)
else()
    target_compile_options(fuchsia PRIVATE -Wall -Wextra -Wpedantic)
endif()