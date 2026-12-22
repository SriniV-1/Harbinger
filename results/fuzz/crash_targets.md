# Fuzz targets: likeliest next crash sites (forecast date 2026-10-01)

Crash-site model trained on quarters closed by that date; top 10 functions per project. 65% of targets are reachable from an existing harness (focus fuzzing there); the rest need new harnesses.

| project                           |   targets |   reachable |
|:----------------------------------|----------:|------------:|
| AcademySoftwareFoundation/openexr |     10.00 |        0.30 |
| Blosc/c-blosc2                    |     10.00 |        1.00 |
| LibreDWG/libredwg                 |     10.00 |        1.00 |
| OpenSC/OpenSC                     |     10.00 |        0.50 |
| VirusTotal/yara                   |     10.00 |        0.10 |
| assimp/assimp                     |     10.00 |        0.40 |
| bellard/quickjs                   |     10.00 |        0.60 |
| cisco/openh264                    |     10.00 |        0.70 |
| curl/curl                         |     10.00 |        0.30 |
| espeak-ng/espeak-ng               |     10.00 |        0.90 |
| file/file                         |     10.00 |        1.00 |
| fluent/fluent-bit                 |     10.00 |        0.80 |
| gpac/gpac                         |     10.00 |        0.20 |
| harfbuzz/harfbuzz                 |     10.00 |        0.80 |
| libjxl/libjxl                     |     10.00 |        1.00 |
| mm2/Little-CMS                    |     10.00 |        0.50 |
| mruby/mruby                       |     10.00 |        0.70 |
| ntop/nDPI                         |     10.00 |        0.80 |
| openthread/openthread             |     10.00 |        0.90 |
| radare/radare2                    |     10.00 |        0.70 |
| samtools/htslib                   |     10.00 |        1.00 |
| seladb/PcapPlusPlus               |     10.00 |        0.60 |
| unicorn-engine/unicorn            |     10.00 |        0.40 |
| wolfssl/wolfssl                   |     10.00 |        0.50 |

| project                           | path                                                  | name                                    |       loc |   fuzz_reachable |   fuzz_dist |   p_crash |
|:----------------------------------|:------------------------------------------------------|:----------------------------------------|----------:|-----------------:|------------:|----------:|
| seladb/PcapPlusPlus               | Common++/src/GeneralUtils.cpp                         | pcpp::byteArrayToHexString              |   21.0000 |           1.0000 |      3.0000 |    0.4490 |
| assimp/assimp                     | code/Common/Exporter.cpp                              | Exporter::ExportToBlob                  |   24.0000 |           1.0000 |      1.0000 |    0.3160 |
| samtools/htslib                   | cram/cram_encode.c                                    | cram_encode_container                   |  698.0000 |           1.0000 |      5.0000 |    0.2901 |
| LibreDWG/libredwg                 | src/in_dxf.c                                          | dwg_read_dxf                            |  289.0000 |           1.0000 |      1.0000 |    0.2625 |
| ntop/nDPI                         | src/lib/ndpi_main.c                                   | ndpi_detection_process_packet           |   24.0000 |           1.0000 |      1.0000 |    0.2534 |
| seladb/PcapPlusPlus               | Packet++/src/Packet.cpp                               | Packet::shortenLayer                    |   57.0000 |           1.0000 |      3.0000 |    0.2124 |
| seladb/PcapPlusPlus               | Packet++/src/Packet.cpp                               | Packet::extendLayer                     |   72.0000 |           1.0000 |      3.0000 |    0.2109 |
| assimp/assimp                     | code/Common/Exporter.cpp                              | Exporter::Export                        |  146.0000 |           1.0000 |      2.0000 |    0.2108 |
| OpenSC/OpenSC                     | src/libopensc/sec.c                                   | sc_compute_signature                    |   15.0000 |           0.0000 |     -1.0000 |    0.1865 |
| LibreDWG/libredwg                 | src/in_dxf.c                                          | dxf_entities_read                       |  120.0000 |           1.0000 |      2.0000 |    0.1839 |
| assimp/assimp                     | code/AssetLib/glTF2/glTF2Asset.h                      | glTF2::LazyDict::WriteObjects           |    1.0000 |           0.0000 |     -1.0000 |    0.1759 |
| seladb/PcapPlusPlus               | Packet++/src/SomeIpSdLayer.cpp                        | SomeIpSdEntry::SomeIpSdEntry            |   51.0000 |           0.0000 |     -1.0000 |    0.1728 |
| seladb/PcapPlusPlus               | Packet++/src/Layer.cpp                                | Layer::extendLayer                      |   26.0000 |           1.0000 |      3.0000 |    0.1706 |
| Blosc/c-blosc2                    | blosc/blosc2.c                                        | do_job                                  |   34.0000 |           1.0000 |      3.0000 |    0.1643 |
| samtools/htslib                   | cram/cram_decode.c                                    | cram_next_slice                         |  271.0000 |           1.0000 |      6.0000 |    0.1567 |
| seladb/PcapPlusPlus               | Packet++/src/DnsLayer.cpp                             | DnsLayer::extendLayer                   |   13.0000 |           1.0000 |      3.0000 |    0.1517 |
| assimp/assimp                     | include/assimp/Exporter.hpp                           | Exporter::Export                        |    5.0000 |           0.0000 |     -1.0000 |    0.1464 |
| ntop/nDPI                         | src/lib/ndpi_main.c                                   | load_protocols_file_fd                  |   63.0000 |           1.0000 |      1.0000 |    0.1393 |
| samtools/htslib                   | cram/cram_decode.c                                    | cram_decode_compression_header          |  392.0000 |           1.0000 |      7.0000 |    0.1391 |
| assimp/assimp                     | include/assimp/Exporter.hpp                           | Exporter::ExportToBlob                  |    4.0000 |           1.0000 |      1.0000 |    0.1332 |
| assimp/assimp                     | code/Common/SceneCombiner.cpp                         | SceneCombiner::CopyScene                |   57.0000 |           1.0000 |      3.0000 |    0.1315 |
| ntop/nDPI                         | src/lib/protocols/ssh.c                               | ndpi_search_ssh_tcp                     |  150.0000 |           0.0000 |     -1.0000 |    0.1272 |
| ntop/nDPI                         | src/lib/protocols/tls.c                               | processClientServerHello                | 1222.0000 |           1.0000 |      1.0000 |    0.1256 |
| Blosc/c-blosc2                    | blosc/blosc2.c                                        | blosc2_compress                         |  199.0000 |           1.0000 |      1.0000 |    0.1209 |
| LibreDWG/libredwg                 | src/encode.c                                          | dwg_encode                              | 1771.0000 |           1.0000 |      1.0000 |    0.1201 |
| cisco/openh264                    | codec/decoder/plus/src/welsDecoderExt.cpp             | CWelsDecoder::DecodeFrame2WithCtx       |  182.0000 |           1.0000 |      3.0000 |    0.1172 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXR/ImfDeepScanLineInputFile.cpp          | ScanLineProcess::run_decode             |   60.0000 |           1.0000 |      4.0000 |    0.1163 |
| gpac/gpac                         | src/filters/inspect.c                                 | inspect_process                         |  148.0000 |           0.0000 |     -1.0000 |    0.1152 |
| samtools/htslib                   | cram/cram_codecs.c                                    | cram_decoder_init                       |   18.0000 |           1.0000 |      8.0000 |    0.1081 |
| OpenSC/OpenSC                     | src/libopensc/card.c                                  | sc_update_binary                        |   54.0000 |           1.0000 |      4.0000 |    0.1048 |
| seladb/PcapPlusPlus               | Packet++/src/DnsResource.cpp                          | IDnsResource::decodeName                |  105.0000 |           0.0000 |     -1.0000 |    0.1004 |
| gpac/gpac                         | src/scenegraph/base_scenegraph.c                      | gf_node_unregister                      |   96.0000 |           0.0000 |     -1.0000 |    0.0998 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/internal_dwa.c                    | internal_exr_undo_dwaa                  |   38.0000 |           0.0000 |     -1.0000 |    0.0995 |
| assimp/assimp                     | code/Common/DefaultLogger.cpp                         | DefaultLogger::WriteToStreams           |   32.0000 |           0.0000 |     -1.0000 |    0.0992 |
| assimp/assimp                     | code/AssetLib/glTF/glTFAsset.h                        | glTF::LazyDict::WriteObjects            |    1.0000 |           0.0000 |     -1.0000 |    0.0990 |
| assimp/assimp                     | code/AssetLib/FBX/FBXExporter.cpp                     | FBXExporter::ExportBinary               |   36.0000 |           0.0000 |     -1.0000 |    0.0980 |
| seladb/PcapPlusPlus               | Pcap++/src/MBufRawPacket.cpp                          | MBufRawPacket::insertData               |   19.0000 |           0.0000 |     -1.0000 |    0.0965 |
| seladb/PcapPlusPlus               | Packet++/src/DnsResourceData.cpp                      | IDnsResourceData::decodeName            |   10.0000 |           0.0000 |     -1.0000 |    0.0948 |
| gpac/gpac                         | src/filter_core/filter.c                              | gf_filter_process_task                  |  225.0000 |           0.0000 |     -1.0000 |    0.0938 |
| gpac/gpac                         | src/scenegraph/base_scenegraph.c                      | gf_sg_reset                             |  219.0000 |           0.0000 |     -1.0000 |    0.0937 |
| assimp/assimp                     | code/AssetLib/STEPParser/STEPFileReader.h             | Assimp::STEP::ReadFile                  |    3.0000 |           0.0000 |     -1.0000 |    0.0920 |
| Blosc/c-blosc2                    | blosc/blosc2.c                                        | blosc_run_decompression_with_context    |   30.0000 |           1.0000 |      2.0000 |    0.0918 |
| OpenSC/OpenSC                     | src/libopensc/card-oberthur.c                         | auth_update_binary                      |   36.0000 |           0.0000 |     -1.0000 |    0.0909 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/unpack.c                          | generic_unpack                          |   61.0000 |           0.0000 |     -1.0000 |    0.0904 |
| seladb/PcapPlusPlus               | Packet++/src/DnsLayer.cpp                             | DnsLayer::shortenLayer                  |   13.0000 |           1.0000 |      3.0000 |    0.0891 |
| samtools/htslib                   | cram/cram_decode.c                                    | cram_decode_slice                       |  688.0000 |           1.0000 |      7.0000 |    0.0871 |
| samtools/htslib                   | cram/cram_io.c                                        | cram_flush_container_mt                 |   46.0000 |           1.0000 |      3.0000 |    0.0846 |
| LibreDWG/libredwg                 | src/free.c                                            | dwg_free_object                         |  296.0000 |           1.0000 |      2.0000 |    0.0822 |
| ntop/nDPI                         | src/lib/protocols/quic.c                              | process_tls                             |   34.0000 |           1.0000 |      1.0000 |    0.0821 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/compression.c                     | exr_uncompress_chunk                    |   87.0000 |           0.0000 |     -1.0000 |    0.0813 |
| cisco/openh264                    | codec/decoder/plus/src/welsDecoderExt.cpp             | CWelsDecoder::ReorderPicturesInDisplay  |   37.0000 |           1.0000 |      4.0000 |    0.0804 |
| bellard/quickjs                   | libregexp.c                                           | re_parse_term                           |  526.0000 |           1.0000 |      4.0000 |    0.0787 |
| LibreDWG/libredwg                 | src/free.c                                            | dwg_free                                |   97.0000 |           1.0000 |      1.0000 |    0.0784 |
| samtools/htslib                   | cram/cram_io.c                                        | cram_close                              |  100.0000 |           1.0000 |      2.0000 |    0.0772 |
| gpac/gpac                         | src/media_tools/avilib.c                              | avi_parse_input_file                    |  985.0000 |           0.0000 |     -1.0000 |    0.0766 |
| cisco/openh264                    | codec/decoder/plus/src/welsDecoderExt.cpp             | CWelsDecoder::DecodeFrame2              |    7.0000 |           1.0000 |      2.0000 |    0.0754 |
| ntop/nDPI                         | src/lib/ndpi_main.c                                   | ndpi_free_flow_data                     |  126.0000 |           1.0000 |      1.0000 |    0.0731 |
| LibreDWG/libredwg                 | src/in_dxf.c                                          | new_object                              | 3693.0000 |           1.0000 |      3.0000 |    0.0714 |
| file/file                         | src/apprentice.c                                      | file_apprentice                         |   78.0000 |           1.0000 |      2.0000 |    0.0703 |
| gpac/gpac                         | src/media_tools/avilib.c                              | AVI_open_input_file                     |   37.0000 |           0.0000 |     -1.0000 |    0.0687 |
| file/file                         | src/apprentice.c                                      | load_1                                  |   85.0000 |           1.0000 |      5.0000 |    0.0672 |
| LibreDWG/libredwg                 | src/decode.c                                          | dwg_decode                              |  129.0000 |           1.0000 |      1.0000 |    0.0664 |
| LibreDWG/libredwg                 | src/in_dxf.c                                          | dxf_tables_read                         |  315.0000 |           1.0000 |      2.0000 |    0.0622 |
| LibreDWG/libredwg                 | src/in_dxf.c                                          | dxf_blocks_read                         |  311.0000 |           1.0000 |      2.0000 |    0.0621 |
| curl/curl                         | lib/ftp.c                                             | ftp_pp_statemachine                     |  321.0000 |           0.0000 |     -1.0000 |    0.0619 |
| Blosc/c-blosc2                    | blosc/blosc2.c                                        | blosc_compress_context                  |  104.0000 |           1.0000 |      2.0000 |    0.0611 |
| LibreDWG/libredwg                 | src/in_json.c                                         | dwg_read_json                           |  216.0000 |           1.0000 |      1.0000 |    0.0527 |
| OpenSC/OpenSC                     | src/libopensc/card-oberthur.c                         | write_publickey                         |   70.0000 |           0.0000 |     -1.0000 |    0.0526 |
| gpac/gpac                         | src/scenegraph/base_scenegraph.c                      | gf_sg_del                               |   58.0000 |           0.0000 |     -1.0000 |    0.0519 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/decoding.c                        | exr_decoding_run                        |  149.0000 |           1.0000 |      1.0000 |    0.0512 |
| ntop/nDPI                         | src/lib/protocols/http.c                              | ndpi_check_http_tcp                     |  103.0000 |           1.0000 |      2.0000 |    0.0507 |
| Blosc/c-blosc2                    | blosc/frame.c                                         | frame_to_schunk                         |  322.0000 |           1.0000 |      2.0000 |    0.0503 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXR/ImfScanLineInputFile.cpp              | ScanLineProcess::run_decode             |   48.0000 |           0.0000 |     -1.0000 |    0.0502 |
| Blosc/c-blosc2                    | blosc/blosc2.c                                        | blosc_d                                 |  448.0000 |           1.0000 |      5.0000 |    0.0491 |
| Blosc/c-blosc2                    | blosc/blosc2.c                                        | blosc2_free_ctx                         |  106.0000 |           1.0000 |      2.0000 |    0.0490 |
| Blosc/c-blosc2                    | blosc/schunk.c                                        | blosc2_schunk_free                      |   49.0000 |           1.0000 |      1.0000 |    0.0489 |
| bellard/quickjs                   | libregexp.c                                           | re_parse_disjunction                    |   35.0000 |           1.0000 |      2.0000 |    0.0482 |
| espeak-ng/espeak-ng               | src/libespeak-ng/translateword.c                      | TranslateWord3                          |  624.0000 |           1.0000 |     10.0000 |    0.0481 |
| samtools/htslib                   | cram/cram_io.c                                        | cram_dopen                              |  135.0000 |           1.0000 |      2.0000 |    0.0472 |
| gpac/gpac                         | src/filter_core/filter.c                              | filter_parse_dyn_args                   |  690.0000 |           1.0000 |      5.0000 |    0.0465 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXR/ImfDeepTiledInputFile.cpp             | TileProcess::run_decode                 |   75.0000 |           1.0000 |      2.0000 |    0.0453 |
| samtools/htslib                   | cram/cram_decode.c                                    | cram_first_slice                        |   55.0000 |           1.0000 |      7.0000 |    0.0445 |
| mm2/Little-CMS                    | src/cmsxform.c                                        | CachedXFORM                             |   53.0000 |           0.0000 |     -1.0000 |    0.0445 |
| gpac/gpac                         | src/scenegraph/vrml_route.c                           | gf_sg_route_del                         |   27.0000 |           0.0000 |     -1.0000 |    0.0419 |
| espeak-ng/espeak-ng               | src/libespeak-ng/translate.c                          | TranslateClauseWithTerminator           |  829.0000 |           1.0000 |      7.0000 |    0.0410 |
| samtools/htslib                   | cram/cram_io.c                                        | cram_set_voption                        |  263.0000 |           1.0000 |      3.0000 |    0.0410 |
| ntop/nDPI                         | src/lib/ndpi_memory.c                                 | ndpi_strdup                             |   15.0000 |           1.0000 |      1.0000 |    0.0404 |
| Blosc/c-blosc2                    | blosc/blosc2.c                                        | blosc2_decompress_ctx                   |   20.0000 |           1.0000 |      2.0000 |    0.0401 |
| OpenSC/OpenSC                     | src/libopensc/card-coolkey.c                          | coolkey_rsa_op                          |  112.0000 |           0.0000 |     -1.0000 |    0.0401 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXR/ImfDeepScanLineInputFile.cpp          | DeepScanLineInputFile::readPixels       |   11.0000 |           0.0000 |     -1.0000 |    0.0396 |
| OpenSC/OpenSC                     | src/pkcs15init/pkcs15-lib.c                           | sc_pkcs15init_generate_key              |  148.0000 |           1.0000 |      2.0000 |    0.0389 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/internal_dwa_compressor.h         | DwaCompressor_uncompress                |  579.0000 |           0.0000 |     -1.0000 |    0.0388 |
| gpac/gpac                         | src/filter_core/filter.c                              | gf_filter_new                           |  240.0000 |           1.0000 |      3.0000 |    0.0386 |
| ntop/nDPI                         | src/lib/protocols/ssh.c                               | concat_hash_string                      |  332.0000 |           0.0000 |     -1.0000 |    0.0385 |
| ntop/nDPI                         | src/lib/protocols/http.c                              | check_content_type_and_change_protocol  |  315.0000 |           1.0000 |      3.0000 |    0.0363 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXR/ImfTiledInputFile.cpp                 | TileProcess::run_decode                 |   57.0000 |           0.0000 |     -1.0000 |    0.0361 |
| file/file                         | src/magic.c                                           | magic_buffer                            |   16.0000 |           1.0000 |      1.0000 |    0.0341 |
| espeak-ng/espeak-ng               | src/libespeak-ng/encoding.c                           | string_decoder_getc_utf_8               |   51.0000 |           0.0000 |     -1.0000 |    0.0337 |
| OpenSC/OpenSC                     | src/libopensc/card-coolkey.c                          | coolkey_compute_crypt                   |   22.0000 |           0.0000 |     -1.0000 |    0.0336 |
| Blosc/c-blosc2                    | blosc/schunk.c                                        | blosc2_schunk_from_buffer               |   20.0000 |           1.0000 |      1.0000 |    0.0308 |
| mm2/Little-CMS                    | src/cmscgats.c                                        | ParseIT8                                |   79.0000 |           1.0000 |      2.0000 |    0.0295 |
| espeak-ng/espeak-ng               | src/libespeak-ng/numbers.c                            | TranslateNumber                         |    9.0000 |           1.0000 |     11.0000 |    0.0286 |
| file/file                         | src/apprentice.c                                      | apprentice_load                         |  126.0000 |           1.0000 |      4.0000 |    0.0280 |
| mm2/Little-CMS                    | src/cmsxform.c                                        | cmsDoTransform                          |   16.0000 |           1.0000 |      1.0000 |    0.0278 |
| file/file                         | src/funcs.c                                           | file_buffer                             |  190.0000 |           1.0000 |      2.0000 |    0.0274 |
| harfbuzz/harfbuzz                 | src/hb-subset-instancer-iup.cc                        | iup_delta_optimize                      |   49.0000 |           1.0000 |      7.0000 |    0.0263 |
| espeak-ng/espeak-ng               | src/libespeak-ng/dictionary.c                         | TranslateRules                          |  252.0000 |           1.0000 |     10.0000 |    0.0255 |
| espeak-ng/espeak-ng               | src/libespeak-ng/voices.c                             | LoadVoice                               |  347.0000 |           1.0000 |      3.0000 |    0.0251 |
| espeak-ng/espeak-ng               | src/libespeak-ng/speech.c                             | Synthesize                              |   80.0000 |           1.0000 |      4.0000 |    0.0247 |
| mm2/Little-CMS                    | src/cmsio0.c                                          | cmsCloseProfile                         |   33.0000 |           1.0000 |      1.0000 |    0.0237 |
| mruby/mruby                       | src/vm.c                                              | mrb_vm_exec                             | 1803.0000 |           1.0000 |      6.0000 |    0.0234 |
| file/file                         | src/is_json.c                                         | json_parse                              |   74.0000 |           1.0000 |      4.0000 |    0.0223 |
| cisco/openh264                    | codec/decoder/core/src/decoder_core.cpp               | WelsDec::DecodeCurrentAccessUnit        |  428.0000 |           1.0000 |      6.0000 |    0.0217 |
| file/file                         | src/compress.c                                        | file_zmagic                             |  115.0000 |           1.0000 |      3.0000 |    0.0214 |
| OpenSC/OpenSC                     | src/libopensc/asn1.c                                  | asn1_decode                             |   91.0000 |           1.0000 |      3.0000 |    0.0209 |
| OpenSC/OpenSC                     | src/libopensc/sc.c                                    | sc_file_free                            |   18.0000 |           1.0000 |      2.0000 |    0.0187 |
| espeak-ng/espeak-ng               | src/libespeak-ng/dictionary.c                         | Lookup                                  |   31.0000 |           1.0000 |     11.0000 |    0.0186 |
| OpenSC/OpenSC                     | src/pkcs15init/pkcs15-lib.c                           | sc_pkcs15init_add_object                |   56.0000 |           1.0000 |      3.0000 |    0.0170 |
| mm2/Little-CMS                    | src/cmslut.c                                          | _LUTeval16                              |   22.0000 |           0.0000 |     -1.0000 |    0.0162 |
| file/file                         | src/cdf.c                                             | cdf_unpack_summary_info                 |   29.0000 |           1.0000 |      6.0000 |    0.0162 |
| wolfssl/wolfssl                   | wolfcrypt/src/aes.c                                   | AesEncrypt_C                            |  303.0000 |           1.0000 |      7.0000 |    0.0162 |
| espeak-ng/espeak-ng               | src/libespeak-ng/synthesize.c                         | SpeakNextClause                         |   65.0000 |           1.0000 |      5.0000 |    0.0153 |
| espeak-ng/espeak-ng               | src/libespeak-ng/readclause.c                         | ReadClause                              |  504.0000 |           1.0000 |      8.0000 |    0.0151 |
| mruby/mruby                       | mrbgems/mruby-bigint/core/bigint.c                    | udiv                                    |  154.0000 |           1.0000 |     15.0000 |    0.0150 |
| mm2/Little-CMS                    | src/cmsopt.c                                          | OptimizeMatrixShaper                    |  126.0000 |           0.0000 |     -1.0000 |    0.0148 |
| curl/curl                         | lib/http.c                                            | output_auth_headers                     |  156.0000 |           0.0000 |     -1.0000 |    0.0133 |
| mm2/Little-CMS                    | src/cmspack.c                                         | UnrollChunkyBytes                       |   65.0000 |           0.0000 |     -1.0000 |    0.0131 |
| mm2/Little-CMS                    | src/cmsps2.c                                          | cmsGetPostScriptCRD                     |   23.0000 |           1.0000 |      1.0000 |    0.0122 |
| file/file                         | src/readcdf.c                                         | cdf_check_summary_info                  |   47.0000 |           1.0000 |      4.0000 |    0.0121 |
| mm2/Little-CMS                    | src/cmsio0.c                                          | cmsReadTag                              |  142.0000 |           1.0000 |      1.0000 |    0.0114 |
| mm2/Little-CMS                    | src/cmspack.c                                         | PackChunkyBytes                         |   64.0000 |           0.0000 |     -1.0000 |    0.0114 |
| cisco/openh264                    | codec/decoder/core/src/decoder.cpp                    | WelsDec::WelsDecodeBs                   |  205.0000 |           1.0000 |      4.0000 |    0.0112 |
| VirusTotal/yara                   | libyara/modules/pe/pe.c                               | pe_parse_delayed_imports                |  214.0000 |           0.0000 |     -1.0000 |    0.0110 |
| file/file                         | src/is_json.c                                         | file_is_json                            |   42.0000 |           1.0000 |      3.0000 |    0.0105 |
| bellard/quickjs                   | run-test262.c                                         | eval_buf                                |  193.0000 |           0.0000 |     -1.0000 |    0.0103 |
| cisco/openh264                    | codec/decoder/plus/src/welsDecoderExt.cpp             | WelsDec::ConstructAccessUnit            |   20.0000 |           0.0000 |     -1.0000 |    0.0097 |
| cisco/openh264                    | codec/decoder/core/src/decoder_core.cpp               | WelsDec::CheckAndFinishLastPic          |   67.0000 |           1.0000 |      5.0000 |    0.0087 |
| bellard/quickjs                   | run-test262.c                                         | run_test                                |  253.0000 |           0.0000 |     -1.0000 |    0.0086 |
| harfbuzz/harfbuzz                 | src/hb-subset-instancer-iup.cc                        | _iup_contour_optimize                   |  170.0000 |           1.0000 |      8.0000 |    0.0073 |
| VirusTotal/yara                   | libyara/modules/dotnet/dotnet.c                       | dotnet_parse_com                        |   84.0000 |           0.0000 |     -1.0000 |    0.0073 |
| cisco/openh264                    | codec/decoder/core/src/parse_mb_syn_cabac.cpp         | WelsDec::ParseInterBMotionInfoCabac     |  355.0000 |           0.0000 |     -1.0000 |    0.0067 |
| bellard/quickjs                   | libregexp.c                                           | lre_compile                             |   93.0000 |           1.0000 |      1.0000 |    0.0065 |
| cisco/openh264                    | codec/decoder/core/src/decode_slice.cpp               | WelsDecodeMbCabacBSliceBaseMode0        |  240.0000 |           0.0000 |     -1.0000 |    0.0064 |
| VirusTotal/yara                   | libyara/modules/macho/macho.c                         | macho_parse_file                        |  118.0000 |           0.0000 |     -1.0000 |    0.0063 |
| VirusTotal/yara                   | libyara/modules/dotnet/dotnet.c                       | dotnet_parse_tilde                      |  161.0000 |           0.0000 |     -1.0000 |    0.0063 |
| VirusTotal/yara                   | libyara/modules/dex/dex.c                             | dex_parse                               |  519.0000 |           0.0000 |     -1.0000 |    0.0062 |
| cisco/openh264                    | codec/decoder/core/src/decoder.cpp                    | WelsDec::SyncPictureResolutionExt       |   33.0000 |           1.0000 |      5.0000 |    0.0061 |
| bellard/quickjs                   | run-test262.c                                         | main                                    |  327.0000 |           0.0000 |     -1.0000 |    0.0055 |
| harfbuzz/harfbuzz                 | src/hb-ot-var-common.hh                               | OT::tuple_delta_t::optimize             |   77.0000 |           1.0000 |      6.0000 |    0.0052 |
| VirusTotal/yara                   | libyara/modules/dotnet/dotnet.c                       | parse_signature_type                    |  377.0000 |           0.0000 |     -1.0000 |    0.0050 |
| bellard/quickjs                   | quickjs-libc.c                                        | js_printf_internal                      |  216.0000 |           0.0000 |     -1.0000 |    0.0050 |
| harfbuzz/harfbuzz                 | src/hb-vector-paint-pdf.cc                            | hb_vector_paint_render_pdf              |  160.0000 |           1.0000 |      3.0000 |    0.0049 |
| curl/curl                         | lib/multi.c                                           | multi_runsingle                         |  178.0000 |           1.0000 |      5.0000 |    0.0049 |
| VirusTotal/yara                   | libyara/modules/dotnet/dotnet.c                       | dotnet_parse_tilde_2                    | 1197.0000 |           0.0000 |     -1.0000 |    0.0048 |
| harfbuzz/harfbuzz                 | src/hb-gpu-paint.cc                                   | hb_gpu_paint_encode                     |  154.0000 |           1.0000 |      1.0000 |    0.0046 |
| VirusTotal/yara                   | libyara/modules/macho/macho.c                         | macho_parse_fat_file                    |   58.0000 |           0.0000 |     -1.0000 |    0.0046 |
| curl/curl                         | lib/http.c                                            | Curl_http_follow                        |  260.0000 |           0.0000 |     -1.0000 |    0.0045 |
| bellard/quickjs                   | libregexp.c                                           | re_parse_nested_class                   |  156.0000 |           1.0000 |      6.0000 |    0.0045 |
| harfbuzz/harfbuzz                 | src/hb-vector-draw.cc                                 | hb_vector_draw_render_pdf               |  114.0000 |           1.0000 |      3.0000 |    0.0045 |
| openthread/openthread             | src/cli/cli_utils.cpp                                 | Utils::OutputLine                       |   12.0000 |           1.0000 |      3.0000 |    0.0043 |
| VirusTotal/yara                   | libyara/grammar.c                                     | yyparse                                 | 3632.0000 |           1.0000 |      3.0000 |    0.0042 |
| curl/curl                         | lib/multi.c                                           | multi_wait                              |  121.0000 |           1.0000 |      6.0000 |    0.0039 |
| libjxl/libjxl                     | lib/jxl/decode.cc                                     | HandleBoxes                             |  488.0000 |           1.0000 |      3.0000 |    0.0039 |
| bellard/quickjs                   | libregexp.c                                           | lre_exec_backtrack                      |  548.0000 |           1.0000 |      2.0000 |    0.0038 |
| curl/curl                         | lib/ftp.c                                             | ftp_doing                               |   20.0000 |           0.0000 |     -1.0000 |    0.0038 |
| harfbuzz/harfbuzz                 | src/hb-gpu-draw.cc                                    | hb_gpu_draw_encode                      |  443.0000 |           1.0000 |      1.0000 |    0.0037 |
| VirusTotal/yara                   | libyara/modules/pe/pe.c                               | pe_parse_delay_import_dll_name          |   14.0000 |           0.0000 |     -1.0000 |    0.0036 |
| libjxl/libjxl                     | lib/jxl/decode.cc                                     | JxlDecoderProcessInput                  |   50.0000 |           1.0000 |      2.0000 |    0.0035 |
| fluent/fluent-bit                 | lib/cmetrics/src/cmt_decode_msgpack.c                 | unpack_meta_opts                        |   23.0000 |           0.0000 |     -1.0000 |    0.0034 |
| harfbuzz/harfbuzz                 | src/hb-gpu-paint.cc                                   | hb_gpu_paint_emit_sweep                 |  100.0000 |           0.0000 |     -1.0000 |    0.0033 |
| harfbuzz/harfbuzz                 | src/hb-vector-paint-svg.cc                            | hb_vector_paint_render_svg              |   78.0000 |           1.0000 |      3.0000 |    0.0032 |
| bellard/quickjs                   | libregexp.c                                           | get_class_atom                          |  180.0000 |           1.0000 |      5.0000 |    0.0031 |
| mruby/mruby                       | mrbgems/mruby-compiler/src/codegen.c                  | codegen                                 | 2267.0000 |           0.0000 |     -1.0000 |    0.0031 |
| curl/curl                         | lib/easy.c                                            | easy_transfer                           |  771.0000 |           0.0000 |     -1.0000 |    0.0030 |
| mruby/mruby                       | mrbgems/mruby-compiler/src/codegen.c                  | codegen_pattern_1                       |  712.0000 |           0.0000 |     -1.0000 |    0.0030 |
| mruby/mruby                       | mrbgems/mruby-bigint/core/bigint.c                    | mpz_mdiv                                |   24.0000 |           1.0000 |     14.0000 |    0.0028 |
| harfbuzz/harfbuzz                 | src/hb-gpu-paint.cc                                   | hb_gpu_paint_emit_radial                |   87.0000 |           0.0000 |     -1.0000 |    0.0028 |
| curl/curl                         | lib/ftp.c                                             | wc_statemach                            |  133.0000 |           0.0000 |     -1.0000 |    0.0026 |
| libjxl/libjxl                     | lib/jxl/render_pipeline/low_memory_render_pipeline.cc | LowMemoryRenderPipeline::ProcessBuffers |  103.0000 |           1.0000 |      8.0000 |    0.0026 |
| curl/curl                         | lib/connect.c                                         | Curl_conn_connect                       |  121.0000 |           1.0000 |      7.0000 |    0.0024 |
| mruby/mruby                       | src/string.c                                          | mrb_memsearch                           |   18.0000 |           1.0000 |     12.0000 |    0.0021 |
| curl/curl                         | lib/http.c                                            | Curl_http                               |   83.0000 |           0.0000 |     -1.0000 |    0.0021 |
| fluent/fluent-bit                 | lib/cfl/src/cfl_sds.c                                 | cfl_sds_len                             |    8.0000 |           1.0000 |      2.0000 |    0.0020 |
| wolfssl/wolfssl                   | wolfcrypt/src/aes.c                                   | wc_AesCbcEncrypt                        |   73.0000 |           1.0000 |      4.0000 |    0.0020 |
| libjxl/libjxl                     | lib/jxl/render_pipeline/low_memory_render_pipeline.cc | LowMemoryRenderPipeline::RenderRect     |  212.0000 |           1.0000 |      9.0000 |    0.0019 |
| mruby/mruby                       | src/string.c                                          | str_convert_range                       |   38.0000 |           1.0000 |      9.0000 |    0.0019 |
| libjxl/libjxl                     | lib/jxl/dec_frame.cc                                  | FrameDecoder::Flush                     |   61.0000 |           1.0000 |      4.0000 |    0.0018 |
| libjxl/libjxl                     | lib/jxl/encode.cc                                     | JxlEncoder::ProcessOneEnqueuedInput     |  524.0000 |           1.0000 |      4.0000 |    0.0017 |
| wolfssl/wolfssl                   | src/internal.c                                        | Encrypt                                 |  184.0000 |           0.0000 |     -1.0000 |    0.0017 |
| mruby/mruby                       | src/string.c                                          | mrb_str_split_m                         |  104.0000 |           0.0000 |     -1.0000 |    0.0016 |
| mruby/mruby                       | src/vm.c                                              | mrb_funcall_with_block                  |   70.0000 |           1.0000 |      3.0000 |    0.0016 |
| libjxl/libjxl                     | lib/jxl/dec_frame.cc                                  | FrameDecoder::ProcessACGroup            |   78.0000 |           1.0000 |      5.0000 |    0.0016 |
| libjxl/libjxl                     | lib/jxl/decode_to_jpeg.cc                             | JxlToJpegDecoder::Process               |   64.0000 |           1.0000 |      4.0000 |    0.0016 |
| mruby/mruby                       | src/vm.c                                              | mrb_vm_run                              |   30.0000 |           1.0000 |      5.0000 |    0.0015 |
| unicorn-engine/unicorn            | qemu/target/i386/translate.c                          | disas_insn                              | 4409.0000 |           0.0000 |     -1.0000 |    0.0014 |
| wolfssl/wolfssl                   | wolfcrypt/src/pwdbased.c                              | wc_PKCS12_PBKDF_ex                      |  236.0000 |           1.0000 |      5.0000 |    0.0014 |
| libjxl/libjxl                     | lib/jxl/render_pipeline/low_memory_render_pipeline.cc | LowMemoryRenderPipeline::RenderPadding  |   21.0000 |           1.0000 |      9.0000 |    0.0014 |
| libjxl/libjxl                     | lib/jxl/dec_modular.cc                                | ModularFrameDecoder::DecodeGroup        |   95.0000 |           1.0000 |      6.0000 |    0.0013 |
| fluent/fluent-bit                 | lib/cmetrics/src/cmt_mpack_utils.c                    | cmt_mpack_unpack_map                    |   83.0000 |           1.0000 |      3.0000 |    0.0013 |
| openthread/openthread             | src/core/thread/mle.cpp                               | Mle::Restore                            | 5744.0000 |           1.0000 |      7.0000 |    0.0013 |
| wolfssl/wolfssl                   | wolfcrypt/src/aes.c                                   | AesDecrypt_C                            |  262.0000 |           1.0000 |      9.0000 |    0.0013 |
| unicorn-engine/unicorn            | qemu/target/arm/translate.c                           | disas_neon_data_insn                    | 2056.0000 |           0.0000 |     -1.0000 |    0.0013 |
| wolfssl/wolfssl                   | wolfcrypt/src/port/silabs/silabs_aes.c                | wc_AesCbcEncrypt                        |   17.0000 |           0.0000 |     -1.0000 |    0.0012 |
| fluent/fluent-bit                 | lib/cmetrics/src/cmt_decode_prometheus.c              | reset_context                           |   34.0000 |           1.0000 |      2.0000 |    0.0012 |
| wolfssl/wolfssl                   | wolfcrypt/src/pkcs7.c                                 | wc_PKCS7_EncodeAuthEnvelopedData        |  568.0000 |           0.0000 |     -1.0000 |    0.0010 |
| fluent/fluent-bit                 | lib/cmetrics/src/cmt_decode_prometheus.c              | cmt_decode_prometheus_create            |   54.0000 |           1.0000 |      1.0000 |    0.0010 |
| fluent/fluent-bit                 | lib/cmetrics/src/cmt_decode_prometheus.c              | finish_metric                           |   41.0000 |           0.0000 |     -1.0000 |    0.0010 |
| wolfssl/wolfssl                   | wolfcrypt/src/pkcs7.c                                 | wc_PKCS7_DecryptKtri                    |  548.0000 |           0.0000 |     -1.0000 |    0.0010 |
| wolfssl/wolfssl                   | wolfcrypt/src/random.c                                | Hash512_DRBG_Generate                   |  195.0000 |           1.0000 |     13.0000 |    0.0009 |
| unicorn-engine/unicorn            | qemu/tcg/tcg.c                                        | tcg_reg_alloc_op                        |  187.0000 |           1.0000 |      9.0000 |    0.0009 |
| unicorn-engine/unicorn            | qemu/target/sparc/translate.c                         | disas_sparc_insn                        | 2681.0000 |           0.0000 |     -1.0000 |    0.0009 |
| unicorn-engine/unicorn            | qemu/target/i386/unicorn.c                            | reg_write                               |  908.0000 |           1.0000 |      3.0000 |    0.0009 |
| wolfssl/wolfssl                   | wolfcrypt/src/wc_pkcs11.c                             | wc_Pkcs11_CryptoDevCb                   |  357.0000 |           0.0000 |     -1.0000 |    0.0009 |
| unicorn-engine/unicorn            | qemu/target/arm/translate.c                           | disas_iwmmxt_insn                       | 1003.0000 |           0.0000 |     -1.0000 |    0.0008 |
| openthread/openthread             | src/core/net/dns_client.cpp                           | Client::FinalizeQuery                   |   51.0000 |           1.0000 |      9.0000 |    0.0007 |
| openthread/openthread             | src/core/common/message.cpp                           | MessagePool::Allocate                   |   31.0000 |           1.0000 |      1.0000 |    0.0007 |
| unicorn-engine/unicorn            | uc.c                                                  | helper_uc_tracecode                     |   67.0000 |           0.0000 |     -1.0000 |    0.0006 |
| unicorn-engine/unicorn            | qemu/target/i386/unicorn.c                            | reg_read                                |  865.0000 |           1.0000 |      3.0000 |    0.0006 |
| openthread/openthread             | src/core/common/message.cpp                           | MessagePool::NewBuffer                  | 1122.0000 |           1.0000 |      2.0000 |    0.0006 |
| radare/radare2                    | libr/bin/format/mach0/mach0.c                         | init_items                              |  484.0000 |           0.0000 |     -1.0000 |    0.0006 |
| fluent/fluent-bit                 | lib/jsmn/jsmn.h                                       | jsmn_parse                              |  186.0000 |           1.0000 |      3.0000 |    0.0006 |
| unicorn-engine/unicorn            | qemu/target/arm/cpu.c                                 | arm_cpu_realizefn                       |  421.0000 |           0.0000 |     -1.0000 |    0.0005 |
| unicorn-engine/unicorn            | qemu/target/arm/unicorn_arm.c                         | reg_write                               |  206.0000 |           1.0000 |      3.0000 |    0.0005 |
| fluent/fluent-bit                 | src/config_format/flb_cf_yaml.c                       | read_config                             |  190.0000 |           1.0000 |      2.0000 |    0.0005 |
| fluent/fluent-bit                 | lib/onigmo/regparse.c                                 | parse_exp                               |  377.0000 |           1.0000 |      9.0000 |    0.0005 |
| openthread/openthread             | src/cli/cli.cpp                                       | Interpreter::ProcessLine                |   77.0000 |           1.0000 |      2.0000 |    0.0005 |
| openthread/openthread             | src/core/net/ip6.cpp                                  | Headers::DecompressFrom                 |   46.0000 |           1.0000 |      7.0000 |    0.0005 |
| radare/radare2                    | libr/core/cmd.c                                       | r_core_cmd_subst_i                      | 1289.0000 |           1.0000 |      6.0000 |    0.0005 |
| fluent/fluent-bit                 | lib/onigmo/regcomp.c                                  | compile_tree                            |  172.0000 |           1.0000 |      5.0000 |    0.0004 |
| openthread/openthread             | src/cli/cli_dns.cpp                                   | Dns::HandleDnsRecordResponse            |   49.0000 |           0.0000 |     -1.0000 |    0.0004 |
| openthread/openthread             | src/core/border_router/rx_ra_tracker.cpp              | RxRaTracker::AllocateEntry              | 1314.0000 |           1.0000 |      4.0000 |    0.0004 |
| openthread/openthread             | src/core/common/string.cpp                            | ot::IsValidUtf8String                   |   58.0000 |           1.0000 |      7.0000 |    0.0004 |
| radare/radare2                    | libr/util/format.c                                    | r_print_format_internal                 |  933.0000 |           1.0000 |     10.0000 |    0.0004 |
| radare/radare2                    | libr/core/disasm.c                                    | r_core_print_disasm                     |  719.0000 |           0.0000 |     -1.0000 |    0.0003 |
| radare/radare2                    | libr/bin/bobj.c                                       | r_bin_object_set_items                  |  210.0000 |           1.0000 |      4.0000 |    0.0003 |
| radare/radare2                    | libr/bin/format/elf/elf.c                             | _process_symbols_and_imports_in_section |  205.0000 |           1.0000 |      8.0000 |    0.0003 |
| radare/radare2                    | libr/bin/p/bin_dex.c                                  | parse_dex_class_method                  |  320.0000 |           1.0000 |      8.0000 |    0.0003 |
| radare/radare2                    | libr/core/core.c                                      | r_core_serve                            |  308.0000 |           1.0000 |      6.0000 |    0.0003 |
| radare/radare2                    | libr/bin/format/mach0/mach0.c                         | parse_symbols                           |  193.0000 |           0.0000 |     -1.0000 |    0.0002 |
| radare/radare2                    | libr/bin/format/elf/elf.c                             | _process_verneed_state                  |  108.0000 |           1.0000 |     11.0000 |    0.0002 |
