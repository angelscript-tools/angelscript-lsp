include(FetchContent)

# 1.1 JSON Parser (nlohmann/json) — pinned to stable release tag v3.11.3
FetchContent_Declare(json GIT_REPOSITORY https://github.com/nlohmann/json.git GIT_TAG v3.11.3)
FetchContent_MakeAvailable(json)

# 1.2 Logger (spdlog) — pinned to stable release tag v1.13.0
FetchContent_Declare(spdlog GIT_REPOSITORY https://github.com/gabime/spdlog.git GIT_TAG v1.13.0)
FetchContent_MakeAvailable(spdlog)

# 1.4 LSP Framework — pre-2.0 commit (1.3.1 + 16 commits); tracked exception in server/scripts/dependency-pins.json
set(LSP_BUILD_EXAMPLES OFF CACHE BOOL "Disable Examples")
set(LSP_INSTALL OFF CACHE BOOL "Disable Install")
set(BUILD_SHARED_LIBS OFF CACHE BOOL "Build static libraries" FORCE)

FetchContent_Declare(
    lsp_framework
    GIT_REPOSITORY https://github.com/leon-bckl/lsp-framework.git
    GIT_TAG c5cd680693d9f03e105df5de64d2483b28dd7604
)
FetchContent_MakeAvailable(lsp_framework)

# 1.5 Fast Hash Map (unordered_dense) — pinned to stable release tag v4.4.0
FetchContent_Declare(
    unordered_dense
    GIT_REPOSITORY https://github.com/martinus/unordered_dense.git
    GIT_TAG v4.4.0
)
FetchContent_MakeAvailable(unordered_dense)

# 1.6 Unit Testing Framework (doctest) — pinned to stable release tag v2.4.11
FetchContent_Declare(
    doctest
    GIT_REPOSITORY https://github.com/doctest/doctest.git
    GIT_TAG v2.4.11
)
FetchContent_MakeAvailable(doctest)

# Suppress compiler warnings in third-party dependencies across all compilers
if(TARGET lsp)
    if(MSVC)
        target_compile_options(lsp PRIVATE /W0)
    else()
        target_compile_options(lsp PRIVATE -w)
    endif()
    set_target_properties(lsp PROPERTIES INTERFACE_SYSTEM_INCLUDE_DIRECTORIES "$<TARGET_PROPERTY:lsp,INTERFACE_INCLUDE_DIRECTORIES>")
    if(CMAKE_VERSION VERSION_GREATER_EQUAL 3.25)
        set_target_properties(lsp PROPERTIES SYSTEM TRUE)
    endif()
endif()

if(TARGET spdlog)
    if(MSVC)
        target_compile_options(spdlog PRIVATE /W0)
    else()
        target_compile_options(spdlog PRIVATE -w)
    endif()
endif()

if(TARGET nlohmann_json)
    set_target_properties(nlohmann_json PROPERTIES INTERFACE_SYSTEM_INCLUDE_DIRECTORIES "$<TARGET_PROPERTY:nlohmann_json,INTERFACE_INCLUDE_DIRECTORIES>")
    if(CMAKE_VERSION VERSION_GREATER_EQUAL 3.25)
        set_target_properties(nlohmann_json PROPERTIES SYSTEM TRUE)
    endif()
endif()

if(TARGET unordered_dense)
    set_target_properties(unordered_dense PROPERTIES INTERFACE_SYSTEM_INCLUDE_DIRECTORIES "$<TARGET_PROPERTY:unordered_dense,INTERFACE_INCLUDE_DIRECTORIES>")
    if(CMAKE_VERSION VERSION_GREATER_EQUAL 3.25)
        set_target_properties(unordered_dense PROPERTIES SYSTEM TRUE)
    endif()
endif()

if(TARGET doctest)
    set_target_properties(doctest PROPERTIES INTERFACE_SYSTEM_INCLUDE_DIRECTORIES "$<TARGET_PROPERTY:doctest,INTERFACE_INCLUDE_DIRECTORIES>")
    if(CMAKE_VERSION VERSION_GREATER_EQUAL 3.25)
        set_target_properties(doctest PROPERTIES SYSTEM TRUE)
    endif()
    if(MSVC)
        target_compile_options(doctest INTERFACE /wd5285)
    endif()
endif()
