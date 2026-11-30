cmake_minimum_required(VERSION 3.16)
project(OpenTSHandheldCheck LANGUAGES C)

find_package(PkgConfig REQUIRED)
pkg_check_modules(SDL2 REQUIRED IMPORTED_TARGET sdl2)

add_library(opents_handheld_video STATIC video.c)
target_link_libraries(opents_handheld_video PUBLIC PkgConfig::SDL2)
target_include_directories(opents_handheld_video PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}")
target_compile_features(opents_handheld_video PRIVATE c_std_11)

add_executable(opents-handheld-check probe.c)
target_link_libraries(opents-handheld-check PRIVATE opents_handheld_video)
target_compile_features(opents-handheld-check PRIVATE c_std_11)

add_executable(opents-display-test EXCLUDE_FROM_ALL display_test.c)
target_link_libraries(opents-display-test PRIVATE opents_handheld_video)
target_compile_features(opents-display-test PRIVATE c_std_11)

add_executable(opents-ui-presentation-test EXCLUDE_FROM_ALL ui_presentation_test.c)
target_link_libraries(opents-ui-presentation-test PRIVATE opents_handheld_video)
target_compile_features(opents-ui-presentation-test PRIVATE c_std_11)

add_executable(opents-riscv-portability-test EXCLUDE_FROM_ALL "${CMAKE_SOURCE_DIR}/tests/riscv-portability.c")
target_link_libraries(opents-riscv-portability-test PRIVATE miniaudio lzo ${CMAKE_DL_LIBS} m pthread)
target_compile_features(opents-riscv-portability-test PRIVATE c_std_11)
