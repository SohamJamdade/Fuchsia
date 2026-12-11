function(fuchsia_configure_target target_name)
    get_target_property(target_type ${target_name} TYPE)

    if(target_type STREQUAL "INTERFACE_LIBRARY")
        target_compile_features(${target_name} INTERFACE cxx_std_20)
    else()
        target_compile_features(${target_name} PUBLIC cxx_std_20)
    endif()

    if(MSVC)
        if(target_type STREQUAL "INTERFACE_LIBRARY")
            target_compile_options(${target_name} INTERFACE
                /W4
                /permissive-
                /Zc:__cplusplus
                /utf-8
                $<$<CONFIG:Release>:/O2>
            )
        else()
            target_compile_options(${target_name} PRIVATE
                /W4
                /permissive-
                /Zc:__cplusplus
                /utf-8
                $<$<CONFIG:Release>:/O2>
            )
        endif()
        if(target_type STREQUAL "INTERFACE_LIBRARY")
            target_compile_definitions(${target_name} INTERFACE
                NOMINMAX
                WIN32_LEAN_AND_MEAN
                _CRT_SECURE_NO_WARNINGS
            )
        else()
            target_compile_definitions(${target_name} PRIVATE
                NOMINMAX
                WIN32_LEAN_AND_MEAN
                _CRT_SECURE_NO_WARNINGS
            )
        endif()
    else()
        if(target_type STREQUAL "INTERFACE_LIBRARY")
            target_compile_options(${target_name} INTERFACE
                -Wall
                -Wextra
                -Wpedantic
                -Wconversion
                -Wsign-conversion
                $<$<CONFIG:Release>:-O3>
            )
        else()
            target_compile_options(${target_name} PRIVATE
                -Wall
                -Wextra
                -Wpedantic
                -Wconversion
                -Wsign-conversion
                $<$<CONFIG:Release>:-O3>
            )
        endif()
    endif()

    if(FUCHSIA_ENABLE_SANITIZERS AND NOT MSVC)
        if(target_type STREQUAL "INTERFACE_LIBRARY")
            target_compile_options(${target_name} INTERFACE -fsanitize=address,undefined -fno-omit-frame-pointer)
            target_link_options(${target_name} INTERFACE -fsanitize=address,undefined)
        else()
            target_compile_options(${target_name} PRIVATE -fsanitize=address,undefined -fno-omit-frame-pointer)
            target_link_options(${target_name} PRIVATE -fsanitize=address,undefined)
        endif()
    endif()
endfunction()