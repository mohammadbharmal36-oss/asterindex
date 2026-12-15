cmake_minimum_required(VERSION 3.16)
project(MiniSearch LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

find_package(Boost 1.70 REQUIRED)
find_package(CURL REQUIRED)
find_package(SQLite3 REQUIRED)
find_package(Threads REQUIRED)

# Use the dependency sources already checked into this repository.
set(GUMBO_SRC "${CMAKE_CURRENT_SOURCE_DIR}/vendor/gumbo-parser-master/src")
add_library(minisearch_gumbo STATIC
    "${GUMBO_SRC}/attribute.c"
    "${GUMBO_SRC}/char_ref.c"
    "${GUMBO_SRC}/error.c"
    "${GUMBO_SRC}/parser.c"
    "${GUMBO_SRC}/string_buffer.c"
    "${GUMBO_SRC}/string_piece.c"
    "${GUMBO_SRC}/tag.c"
    "${GUMBO_SRC}/tokenizer.c"
    "${GUMBO_SRC}/utf8.c"
    "${GUMBO_SRC}/util.c"
    "${GUMBO_SRC}/vector.c"
)
target_include_directories(minisearch_gumbo SYSTEM PUBLIC "${GUMBO_SRC}")

add_library(minisearch_core STATIC
    src/benchmark/Benchmark.cpp
    src/common/Config.cpp
    src/common/Document.cpp
    src/crawler/HttpDownloader.cpp
    src/crawler/RobotsTxt.cpp
    src/crawler/Url.cpp
    src/crawler/WebCrawler.cpp
    src/engine/SearchEngine.cpp
    src/index/InvertedIndex.cpp
    src/parser/HTMLParser.cpp
    src/processor/TextProcessor.cpp
    src/query/QueryParser.cpp
    src/query/QueryProcessor.cpp
    src/ranking/BM25.cpp
    src/ranking/Ranker.cpp
    src/ranking/TFIDF.cpp
    src/storage/StorageManager.cpp
)
target_include_directories(minisearch_core PUBLIC include)
target_include_directories(minisearch_core SYSTEM PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}/vendor/include")
target_link_libraries(minisearch_core
    PUBLIC CURL::libcurl Threads::Threads
    PRIVATE minisearch_gumbo SQLite::SQLite3
)

add_library(minisearch_http STATIC src/api/SearchAPI.cpp)
target_include_directories(minisearch_http SYSTEM PUBLIC
    "${CMAKE_CURRENT_SOURCE_DIR}/vendor/Crow-master/include"
)
target_compile_definitions(minisearch_http PUBLIC CROW_USE_BOOST)
target_link_libraries(minisearch_http PUBLIC minisearch_core Boost::boost)
if(WIN32)
    target_compile_definitions(minisearch_http PUBLIC _WIN32_WINNT=0x0601)
    target_link_libraries(minisearch_http PUBLIC ws2_32 mswsock)
endif()

add_executable(minisearch src/main.cpp)
target_link_libraries(minisearch PRIVATE minisearch_http)

include(CTest)
if(BUILD_TESTING)
    function(add_minisearch_test target suite)
        add_executable(${target} tests/test_main.cpp ${ARGN})
        target_compile_definitions(${target} PRIVATE
            MINISEARCH_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}"
            MINISEARCH_TEST_TMP="${CMAKE_CURRENT_BINARY_DIR}/test-data/${target}"
        )
        add_test(NAME ${suite} COMMAND ${target})
    endfunction()

    add_minisearch_test(minisearch_tests unit_tests
        tests/crawler_tests.cpp
        tests/document_tests.cpp
        tests/index_tests.cpp
        tests/parser_tests.cpp
        tests/persistence_tests.cpp
        tests/query_tests.cpp
        tests/ranking_tests.cpp
        tests/text_processor_tests.cpp
    )
    target_link_libraries(minisearch_tests PRIVATE minisearch_core)

    add_minisearch_test(minisearch_integration_tests integration_tests tests/integration_tests.cpp)
    target_link_libraries(minisearch_integration_tests PRIVATE minisearch_http)
    set_tests_properties(integration_tests PROPERTIES TIMEOUT 90)
endif()
