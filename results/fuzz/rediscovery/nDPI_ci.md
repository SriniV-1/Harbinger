# Rediscovering known bugs: ntop/nDPI

Each known OSS-Fuzz bug is fuzzed on the version just before its fix: 4 trials x 1800s per arm, same harness and seeds in every arm. 'Forecast' aims libFuzzer (-focus_function) at the top forecast functions from before the fix (up to 5, budget split evenly, shared corpus), skipping functions every seed input already runs; 'oracle' aims at the bug's own crash frame (an upper bound). libFuzzer runs in fork mode and keeps going after crashes, so shallow bugs in old versions do not end a trial. 'loop' is the closed loop: 60-second focused slices over the top forecast functions, each slice given to the function where a crash is still most likely after the fuzzing evidence so far. 'hybrid' alternates plain slices (half the time) with the forecast arm's aimed slices on one corpus. 'afl' is plain AFL++ with CmpLog (one process); 'afl2' two AFL++ processes sharing a queue; 'afl_aim' AFL++ plus libFuzzer slices aimed at the forecast (two processes), sharing inputs both ways.

| arm | trials | rediscovered | other crash kinds | rate |
|---|---|---|---|---|
| afl_all | 188 | 9 | 25.0 | 5% |
| afl_pick | 188 | 11 | 28.0 | 6% |

Distinct bugs rediscovered at least once: afl_all 4, afl_pick 4 (of 47 bugs run).

## How close each approach got

Share of the fuzzer's final inputs that run the buggy function (higher = closer to the bug), mean over bugs; then, bug by bug, how often the approach beat plain fuzzing.

| arm | mean closeness | bugs closer than none | bugs further | sign-test p |
|---|---|---|---|---|
| afl_all | 0.345 | - | - | - |
| afl_pick | 0.342 | - | - | - |

## Per bug

- OSV-2022-325 (2022-04-10, Heap-buffer-overflow READ 1, ndpi_search_tinc <- check_ndpi_detection_func <- ndpi_check_flow_func): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 10 of 1167 in forecast. Found: afl_all 0/4, afl_pick 1/4
- OSV-2022-341 (2022-04-13, Heap-buffer-overflow READ 2, krb_parse <- ndpi_search_kerberos <- check_ndpi_detection_func): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 9 of 1167 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2022-695 (2022-08-09, Segv on unknown address, ndpi_free_flow_data <- ndpi_flow_free <- process_ndpi_collected_info): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 60 of 1222 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2022-1022 (2022-10-06, Stack-buffer-overflow READ {*}, check_content_type_and_change_protocol <- ndpi_search_http_tcp <- check_ndpi_detection_func): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 4 of 1321 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2022-1025 (2022-10-06, Heap-buffer-overflow READ 9, ndpi_search_irc_tcp <- check_ndpi_detection_func <- ndpi_detection_process_packet): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 4 of 1321 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2022-1032 (2022-10-14, Stack-buffer-overflow READ {*}, check_content_type_and_change_protocol <- check_content_type_and_change_protocol <- ndpi_search_http_tcp): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 14 of 1321 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2022-1055 (2022-10-25, UNKNOWN READ, ndpi_search_irc_tcp <- check_ndpi_detection_func <- ndpi_detection_process_packet): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 4 of 1321 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2023-19 (2023-01-19, Heap-buffer-overflow READ {*}, ndpi_search_bittorrent <- check_ndpi_detection_func <- ndpi_check_flow_func): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 2 of 1297 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2023-102 (2023-03-01, Segv on unknown address, ndpi_free_flow_data <- ndpi_free_flow): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 43 of 1297 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2023-219 (2023-03-22, UNKNOWN WRITE, processCertificateElements): harness fuzz_tls_certificate; forecast focus `-`; bug frame rank 6 of 1297 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2023-229 (2023-03-25, Heap-buffer-overflow READ 1, ndpi_workflow_process_packet): harness fuzz_ndpi_reader; forecast focus `-`; bug frame not ranked in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2023-243 (2023-03-30, UNKNOWN WRITE, processCertificateElements): harness fuzz_tls_certificate; forecast focus `-`; bug frame rank 6 of 1297 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2022-376 (2022-04-25, Heap-buffer-overflow READ 2, ndpi_search_raknet <- check_ndpi_detection_func <- ndpi_check_flow_func): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 10 of 1167 in forecast. Found: afl_all 2/4, afl_pick 2/4
- OSV-2023-436 (2023-05-29, Heap-buffer-overflow READ 1, ndpi_check_punycode_string <- ndpi_match_host_subprotocol <- check_content_type_and_change_protocol): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 2 of 1321 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2023-504 (2023-06-21, Heap-buffer-overflow READ 1, ndpi_search_line <- check_ndpi_detection_func <- ndpi_check_flow_func): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 1 of 1321 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2023-509 (2023-06-26, Heap-buffer-overflow WRITE {*}, ndpi_search_thrift_tcp_udp <- check_ndpi_detection_func <- ndpi_check_flow_func): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 1 of 1321 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2023-566 (2023-07-13, Heap-buffer-overflow READ 1, check_content_type_and_change_protocol <- process_response <- ndpi_check_http_tcp): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 1 of 1371 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2023-573 (2023-07-14, Negative-size-param, check_content_type_and_change_protocol <- process_response <- ndpi_check_http_tcp): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 1 of 1371 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2023-776 (2023-08-31, Heap-buffer-overflow READ 2, ndpi_domain_classify_contains <- ndpi_get_custom_category_match <- ndpi_match_host_subprotocol): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 14 of 1371 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2023-1004 (2023-10-11, Heap-buffer-overflow WRITE 11, ndpi_snprintf <- ndpi_serialize_string_int32): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 32 of 1465 in forecast. Found: afl_all 4/4, afl_pick 4/4
- OSV-2023-1093 (2023-10-30, Stack-buffer-overflow WRITE {*}, ndpi_handle_rule <- ndpi_load_protocols_file_fd): harness fuzz_filecfg_protocols; forecast focus `-`; bug frame rank 51 of 1465 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2024-246 (2024-04-06, UNKNOWN READ, ndpi_detection_process_packet): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 71 of 1585 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2022-443 (2022-05-30, Heap-buffer-overflow READ 12, ndpi_search_http_tcp <- check_ndpi_detection_func <- ndpi_check_flow_func): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 10 of 1167 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2024-469 (2024-05-11, Heap-buffer-overflow READ {*}, check_content_type_and_change_protocol <- process_request <- ndpi_check_http_tcp): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 12 of 1585 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2024-552 (2024-06-10, UNKNOWN READ, ndpi_search_zoom <- check_ndpi_detection_func <- ndpi_detection_process_packet): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 29 of 1585 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2024-1326 (2024-11-16, Heap-buffer-overflow READ 16, ndpi_search_mikrotik <- check_ndpi_detection_func <- ndpi_detection_process_packet): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 8 of 1673 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2024-1330 (2024-11-18, Heap-buffer-overflow READ 1, zoom_search_again <- ndpi_detection_process_packet <- ndpi_workflow_process_packet): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 8 of 1673 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2024-1380 (2024-12-13, Index-out-of-bounds, ndpi_search_dns <- search_dns_again <- ndpi_detection_process_packet): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 8 of 1673 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2025-80 (2025-01-31, Segv on unknown address, ndpi_snprintf <- process_ndpi_collected_info <- ndpi_workflow_process_packet): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 68 of 1711 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2025-145 (2025-02-20, Heap-buffer-overflow READ 1, ___interceptor_strncat <- process_ndpi_collected_info <- node_cleanup_walker): harness fuzz_ndpi_reader; forecast focus `-`; bug frame not ranked in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2025-149 (2025-02-21, UNKNOWN READ, processClientServerHello <- processTLSBlock <- ndpi_search_tls_udp): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 2 of 1711 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2025-449 (2025-06-08, Heap-buffer-overflow READ 11, check_content_type_and_change_protocol <- process_request <- ndpi_check_http_tcp): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 4 of 1741 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2022-445 (2022-05-31, Stack-buffer-overflow WRITE {*}, tlsCheckUncommonALPN <- processClientServerHello <- processTLSBlock): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 1 of 1167 in forecast. Found: afl_all 2/4, afl_pick 0/4
- OSV-2025-469 (2025-06-23, Use-of-uninitialized-value, ndpi_strdup <- ndpi_detection_process_packet): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 3 of 1741 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2025-723 (2025-09-11, Heap-buffer-overflow READ 2, processClientServerHello <- process_tls): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 14 of 1753 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2022-483 (2022-06-14, Heap-buffer-overflow READ 4, ndpi_search_dns <- check_ndpi_detection_func <- ndpi_check_flow_func): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 10 of 1167 in forecast. Found: afl_all 1/4, afl_pick 4/4
- OSV-2022-481 (2022-06-14, UNKNOWN READ, ndpi_strdup <- process_ndpi_collected_info <- ndpi_workflow_process_packet): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 23 of 1167 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2022-661 (2022-07-30, Heap-buffer-overflow READ 4, dissect_softether_ip_port <- ndpi_search_softether <- check_ndpi_detection_func): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 9 of 1222 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2022-670 (2022-08-05, Heap-buffer-overflow READ 4, dissect_softether_ip_port <- ndpi_search_softether <- check_ndpi_detection_func): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 9 of 1222 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2022-691 (2022-08-09, Heap-buffer-overflow READ 1, dissect_softether_host_fqdn <- ndpi_search_softether <- check_ndpi_detection_func): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 9 of 1222 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2025-484 (2025-06-22, Heap-buffer-overflow READ 2, load_protocols_file_fd): harness fuzz_filecfg_protocols; forecast focus `-`; bug frame rank 95 of 1741 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2026-21 (2026-01-15, Use-of-uninitialized-value, processTLSBlock <- ndpi_search_dtls <- ndpi_search_tls_wrapper): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 5 of 1832 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2026-659 (2026-04-29, Heap-buffer-overflow WRITE {*}, ___interceptor_strncpy <- concat_hash_string <- ndpi_search_ssh_tcp): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 68 of 1864 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2026-678 (2026-05-02, UNKNOWN WRITE, ___interceptor_strncpy <- concat_hash_string <- ndpi_search_ssh_tcp): harness fuzz_ndpi_reader; forecast focus `-`; bug frame rank 68 of 1864 in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2026-1381 (2026-10-20, Use-of-uninitialized-value, processHandshakeTLSBlock <- ndpi_search_tls_tcp_internal <- ndpi_search_tls_wrapper): harness fuzz_ndpi_reader; forecast focus `-`; bug frame not ranked in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2026-1481 (2026-11-02, Heap-buffer-overflow READ 2, ndpi_search_l2tp <- check_ndpi_detection_func <- ndpi_detection_process_packet): harness fuzz_ndpi_reader; forecast focus `-`; bug frame not ranked in forecast. Found: afl_all 0/4, afl_pick 0/4
- OSV-2026-1585 (2026-11-17, Heap-buffer-overflow READ 1, ndpi_search_dns_tcp_udp_internal <- check_ndpi_detection_func <- ndpi_detection_process_packet): harness fuzz_ndpi_reader; forecast focus `-`; bug frame not ranked in forecast. Found: afl_all 0/4, afl_pick 0/4

Skipped (no harness's seeds reach the crash state): OSV-2023-1364, OSV-2023-1364, OSV-2024-293, OSV-2024-293
