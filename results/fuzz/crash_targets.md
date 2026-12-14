# Fuzz targets: likeliest next crash sites (forecast date 2026-07-01)

Crash-site model trained on quarters closed by that date; top 10 functions per project. 75% of targets are reachable from an existing harness (focus fuzzing there); the rest need new harnesses.

| project                           |   targets |   reachable |
|:----------------------------------|----------:|------------:|
| AcademySoftwareFoundation/openexr |     10.00 |        0.60 |
| Blosc/c-blosc2                    |     10.00 |        1.00 |
| LibreDWG/libredwg                 |     10.00 |        1.00 |
| OpenSC/OpenSC                     |     10.00 |        0.50 |
| VirusTotal/yara                   |     10.00 |        0.60 |
| assimp/assimp                     |     10.00 |        0.30 |
| bellard/quickjs                   |     10.00 |        0.50 |
| cisco/openh264                    |     10.00 |        1.00 |
| curl/curl                         |     10.00 |        0.50 |
| espeak-ng/espeak-ng               |     10.00 |        1.00 |
| file/file                         |     10.00 |        1.00 |
| fluent/fluent-bit                 |     10.00 |        1.00 |
| gpac/gpac                         |     10.00 |        0.40 |
| harfbuzz/harfbuzz                 |     10.00 |        0.90 |
| libjxl/libjxl                     |     10.00 |        0.90 |
| mm2/Little-CMS                    |     10.00 |        0.70 |
| mruby/mruby                       |     10.00 |        0.60 |
| ntop/nDPI                         |     10.00 |        0.90 |
| openthread/openthread             |     10.00 |        0.80 |
| radare/radare2                    |     10.00 |        0.80 |
| samtools/htslib                   |     10.00 |        1.00 |
| seladb/PcapPlusPlus               |     10.00 |        1.00 |
| unicorn-engine/unicorn            |     10.00 |        0.70 |
| wolfssl/wolfssl                   |     10.00 |        0.30 |

| project                           | path                                          | name                                                   |       loc |   fuzz_reachable |   fuzz_dist |   p_crash |
|:----------------------------------|:----------------------------------------------|:-------------------------------------------------------|----------:|-----------------:|------------:|----------:|
| samtools/htslib                   | cram/cram_encode.c                            | cram_encode_container                                  |  715.0000 |           1.0000 |      5.0000 |    0.7953 |
| LibreDWG/libredwg                 | src/in_dxf.c                                  | dwg_read_dxf                                           |  289.0000 |           1.0000 |      1.0000 |    0.3548 |
| LibreDWG/libredwg                 | src/encode.c                                  | dwg_encode                                             | 1771.0000 |           1.0000 |      1.0000 |    0.3410 |
| LibreDWG/libredwg                 | src/out_dxf.c                                 | dwg_write_dxf                                          |   66.0000 |           1.0000 |      1.0000 |    0.3401 |
| samtools/htslib                   | cram/cram_decode.c                            | cram_decode_slice                                      |  681.0000 |           1.0000 |      7.0000 |    0.3252 |
| samtools/htslib                   | cram/cram_decode.c                            | cram_next_slice                                        |  271.0000 |           1.0000 |      6.0000 |    0.3081 |
| LibreDWG/libredwg                 | src/in_json.c                                 | dwg_read_json                                          |  216.0000 |           1.0000 |      1.0000 |    0.2505 |
| LibreDWG/libredwg                 | src/out_dxfb.c                                | dwg_write_dxfb                                         |   60.0000 |           1.0000 |      1.0000 |    0.2110 |
| LibreDWG/libredwg                 | src/decode.c                                  | dwg_decode                                             |  123.0000 |           1.0000 |      1.0000 |    0.2009 |
| LibreDWG/libredwg                 | src/in_json.c                                 | json_OBJECTS                                           |  984.0000 |           1.0000 |      2.0000 |    0.1465 |
| samtools/htslib                   | header.c                                      | sam_hdr_build_from_sam_file                            |  169.0000 |           1.0000 |      4.0000 |    0.1379 |
| gpac/gpac                         | src/isomedia/isom_store.c                     | WriteToFile                                            |  258.0000 |           1.0000 |      3.0000 |    0.1373 |
| OpenSC/OpenSC                     | src/libopensc/card.c                          | sc_update_binary                                       |   55.0000 |           1.0000 |      4.0000 |    0.1221 |
| LibreDWG/libredwg                 | src/in_json.c                                 | _set_struct_field                                      |  874.0000 |           1.0000 |      3.0000 |    0.1163 |
| Blosc/c-blosc2                    | blosc/frame.c                                 | frame_to_schunk                                        |  322.0000 |           1.0000 |      2.0000 |    0.1152 |
| samtools/htslib                   | cram/cram_decode.c                            | cram_decode_compression_header                         |  398.0000 |           1.0000 |      7.0000 |    0.1101 |
| ntop/nDPI                         | src/lib/protocols/tls.c                       | processClientServerHello                               | 1178.0000 |           1.0000 |      1.0000 |    0.1038 |
| samtools/htslib                   | cram/cram_decode.c                            | cram_first_slice                                       |   55.0000 |           1.0000 |      7.0000 |    0.1025 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/internal_dwa_compressor.h | DwaCompressor_uncompress                               |  573.0000 |           0.0000 |     -1.0000 |    0.0979 |
| LibreDWG/libredwg                 | src/in_json.c                                 | json_HEADER                                            |  194.0000 |           1.0000 |      2.0000 |    0.0937 |
| ntop/nDPI                         | src/lib/protocols/http.c                      | check_content_type_and_change_protocol                 |  310.0000 |           1.0000 |      3.0000 |    0.0935 |
| LibreDWG/libredwg                 | src/in_dxf.c                                  | dxf_blocks_read                                        |  304.0000 |           1.0000 |      2.0000 |    0.0924 |
| gpac/gpac                         | src/isomedia/movie_fragments.c                | gf_isom_close_segment                                  |  653.0000 |           1.0000 |      4.0000 |    0.0847 |
| ntop/nDPI                         | src/lib/ndpi_utils.c                          | ndpi_dpi2json                                          |  550.0000 |           1.0000 |      1.0000 |    0.0830 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/internal_dwa_compressor.h | DwaCompressor_compress                                 |  461.0000 |           1.0000 |     10.0000 |    0.0828 |
| OpenSC/OpenSC                     | src/libopensc/card-oberthur.c                 | write_publickey                                        |   70.0000 |           0.0000 |     -1.0000 |    0.0815 |
| OpenSC/OpenSC                     | src/libopensc/sc.c                            | sc_bin_to_hex                                          |   28.0000 |           1.0000 |      2.0000 |    0.0805 |
| ntop/nDPI                         | src/lib/protocols/ssh.c                       | ndpi_search_ssh_tcp                                    |  136.0000 |           0.0000 |     -1.0000 |    0.0748 |
| assimp/assimp                     | code/AssetLib/FBX/FBXExporter.cpp             | FBXExporter::WriteObjects                              | 1430.0000 |           0.0000 |     -1.0000 |    0.0722 |
| samtools/htslib                   | cram/cram_codecs.c                            | cram_decoder_init                                      |   18.0000 |           1.0000 |      8.0000 |    0.0721 |
| Blosc/c-blosc2                    | blosc/blosc2.c                                | read_chunk_header                                      |  115.0000 |           1.0000 |      3.0000 |    0.0716 |
| gpac/gpac                         | src/laser/lsr_dec.c                           | lsr_read_command_list                                  |  178.0000 |           0.0000 |     -1.0000 |    0.0712 |
| gpac/gpac                         | src/scenegraph/base_scenegraph.c              | gf_sg_del                                              |   49.0000 |           0.0000 |     -1.0000 |    0.0665 |
| Blosc/c-blosc2                    | blosc/blosc2.c                                | blosc2_compress_ctx                                    |  186.0000 |           1.0000 |      2.0000 |    0.0658 |
| gpac/gpac                         | src/isomedia/movie_fragments.c                | StoreFragment                                          |  368.0000 |           1.0000 |      4.0000 |    0.0657 |
| gpac/gpac                         | src/bifs/field_decode.c                       | gf_bifs_dec_sf_field                                   |  226.0000 |           0.0000 |     -1.0000 |    0.0652 |
| Blosc/c-blosc2                    | blosc/blosc2.c                                | blosc_d                                                |  449.0000 |           1.0000 |      5.0000 |    0.0651 |
| gpac/gpac                         | src/filter_core/filter.c                      | gf_filter_process_task                                 |  225.0000 |           0.0000 |     -1.0000 |    0.0649 |
| ntop/nDPI                         | src/lib/ndpi_main.c                           | ndpi_init_detection_module                             |  151.0000 |           1.0000 |      1.0000 |    0.0598 |
| ntop/nDPI                         | src/lib/ndpi_memory.c                         | ndpi_strdup                                            |   15.0000 |           1.0000 |      1.0000 |    0.0593 |
| gpac/gpac                         | src/scenegraph/commands.c                     | gf_sg_command_apply                                    |  729.0000 |           0.0000 |     -1.0000 |    0.0576 |
| OpenSC/OpenSC                     | src/libopensc/card.c                          | sc_format_apdu                                         |   13.0000 |           1.0000 |      4.0000 |    0.0562 |
| Blosc/c-blosc2                    | blosc/blosc2.c                                | blosc2_decompress_ctx                                  |   20.0000 |           1.0000 |      2.0000 |    0.0539 |
| gpac/gpac                         | src/isomedia/track.c                          | MergeTrack                                             |  870.0000 |           1.0000 |      5.0000 |    0.0528 |
| Blosc/c-blosc2                    | blosc/blosc2.c                                | blosc_c                                                |  260.0000 |           1.0000 |      5.0000 |    0.0526 |
| ntop/nDPI                         | src/lib/ndpi_main.c                           | ndpi_handle_rule                                       |  298.0000 |           1.0000 |      2.0000 |    0.0516 |
| samtools/htslib                   | header.c                                      | sam_hrecs_parse_single_line                            |   86.0000 |           1.0000 |      5.0000 |    0.0516 |
| gpac/gpac                         | src/scenegraph/svg_attributes.c               | gf_svg_attributes_copy                                 |  250.0000 |           0.0000 |     -1.0000 |    0.0496 |
| OpenSC/OpenSC                     | src/libopensc/sc.c                            | sc_file_free                                           |   18.0000 |           1.0000 |      2.0000 |    0.0494 |
| Blosc/c-blosc2                    | blosc/schunk.c                                | blosc2_schunk_free                                     |   70.0000 |           1.0000 |      1.0000 |    0.0487 |
| ntop/nDPI                         | src/lib/protocols/http.c                      | ndpi_check_http_tcp                                    |  103.0000 |           1.0000 |      2.0000 |    0.0486 |
| ntop/nDPI                         | src/lib/protocols/tls.c                       | ndpi_search_tls_wrapper                                |   49.0000 |           1.0000 |      4.0000 |    0.0485 |
| seladb/PcapPlusPlus               | Packet++/src/Packet.cpp                       | Packet::extendLayer                                    |   72.0000 |           1.0000 |      3.0000 |    0.0468 |
| seladb/PcapPlusPlus               | Packet++/src/BgpLayer.cpp                     | BgpUpdateMessageLayer::setNetworkLayerReachabilityInfo |   40.0000 |           1.0000 |      2.0000 |    0.0467 |
| ntop/nDPI                         | src/lib/ndpi_main.c                           | ndpi_finalize_initialization                           |  472.0000 |           1.0000 |      1.0000 |    0.0466 |
| Blosc/c-blosc2                    | blosc/blosc2.c                                | blosc2_free_ctx                                        |  106.0000 |           1.0000 |      2.0000 |    0.0464 |
| samtools/htslib                   | sam.c                                         | sam_hdr_write                                          |  112.0000 |           1.0000 |      2.0000 |    0.0439 |
| seladb/PcapPlusPlus               | Packet++/src/BgpLayer.cpp                     | BgpUpdateMessageLayer::setWithdrawnRoutes              |   41.0000 |           1.0000 |      2.0000 |    0.0431 |
| samtools/htslib                   | cram/cram_encode.c                            | process_one_read                                       |  651.0000 |           1.0000 |      6.0000 |    0.0422 |
| OpenSC/OpenSC                     | src/libopensc/card-oberthur.c                 | auth_update_binary                                     |   37.0000 |           0.0000 |     -1.0000 |    0.0419 |
| Blosc/c-blosc2                    | blosc/blosc2.c                                | blosc2_create_cctx                                     |  212.0000 |           1.0000 |      2.0000 |    0.0408 |
| OpenSC/OpenSC                     | src/libopensc/sec.c                           | sc_compute_signature                                   |   15.0000 |           0.0000 |     -1.0000 |    0.0407 |
| seladb/PcapPlusPlus               | Packet++/src/Packet.cpp                       | Packet::shortenLayer                                   |   57.0000 |           1.0000 |      3.0000 |    0.0401 |
| Blosc/c-blosc2                    | blosc/schunk.c                                | blosc2_schunk_new                                      |   78.0000 |           1.0000 |      1.0000 |    0.0380 |
| seladb/PcapPlusPlus               | Packet++/src/TelnetLayer.cpp                  | pcpp::getTelnetSequenceType                            |   30.0000 |           1.0000 |      3.0000 |    0.0364 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/internal_b44.c            | uncompress_b44_impl                                    |  136.0000 |           0.0000 |     -1.0000 |    0.0328 |
| seladb/PcapPlusPlus               | Packet++/src/TextBasedProtocol.cpp            | TextBasedProtocolMessage::insertField                  |   64.0000 |           1.0000 |      4.0000 |    0.0328 |
| OpenSC/OpenSC                     | src/libopensc/card-coolkey.c                  | coolkey_rsa_op                                         |  113.0000 |           0.0000 |     -1.0000 |    0.0318 |
| OpenSC/OpenSC                     | src/libopensc/sc.c                            | sc_format_path                                         |   17.0000 |           1.0000 |      2.0000 |    0.0315 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/internal_dwa.c            | internal_exr_undo_dwaa                                 |   38.0000 |           0.0000 |     -1.0000 |    0.0311 |
| OpenSC/OpenSC                     | src/libopensc/log.c                           | sc_color_fprintf_va                                    |   75.0000 |           0.0000 |     -1.0000 |    0.0295 |
| mm2/Little-CMS                    | src/cmsxform.c                                | CachedXFORM                                            |   53.0000 |           0.0000 |     -1.0000 |    0.0288 |
| seladb/PcapPlusPlus               | Packet++/src/BgpLayer.cpp                     | BgpUpdateMessageLayer::setPathAttributes               |   43.0000 |           1.0000 |      2.0000 |    0.0288 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/compression.c             | exr_compress_chunk                                     |  136.0000 |           1.0000 |      8.0000 |    0.0280 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/internal_dwa.c            | internal_exr_undo_dwab                                 |   34.0000 |           0.0000 |     -1.0000 |    0.0276 |
| seladb/PcapPlusPlus               | Packet++/src/GtpLayer.cpp                     | GtpV1Layer::getHeaderLen                               |   33.0000 |           1.0000 |      3.0000 |    0.0272 |
| VirusTotal/yara                   | libyara/grammar.c                             | yyparse                                                | 3632.0000 |           1.0000 |      3.0000 |    0.0267 |
| seladb/PcapPlusPlus               | Packet++/src/BgpLayer.cpp                     | BgpOpenMessageLayer::setOptionalParameters             |   38.0000 |           1.0000 |      2.0000 |    0.0254 |
| seladb/PcapPlusPlus               | Packet++/src/PacketUtils.cpp                  | pcpp::computePseudoHdrChecksum                         |   47.0000 |           1.0000 |      4.0000 |    0.0251 |
| espeak-ng/espeak-ng               | src/libespeak-ng/translate.c                  | TranslateClauseWithTerminator                          |  754.0000 |           1.0000 |      7.0000 |    0.0243 |
| assimp/assimp                     | code/AssetLib/glTF2/glTF2Asset.h              | glTF2::LazyDict::WriteObjects                          |    1.0000 |           0.0000 |     -1.0000 |    0.0238 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/part.c                    | exr_add_part                                           |  162.0000 |           1.0000 |      1.0000 |    0.0221 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/internal_ht.cpp           | ht_apply_impl                                          |  177.0000 |           1.0000 |     10.0000 |    0.0219 |
| assimp/assimp                     | code/Common/Exporter.cpp                      | Exporter::Export                                       |  146.0000 |           1.0000 |      2.0000 |    0.0188 |
| assimp/assimp                     | code/Common/Exporter.cpp                      | Exporter::ExportToBlob                                 |   24.0000 |           1.0000 |      1.0000 |    0.0187 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/decoding.c                | exr_decoding_choose_default_routines                   |  163.0000 |           1.0000 |      1.0000 |    0.0185 |
| AcademySoftwareFoundation/openexr | src/lib/OpenEXRCore/internal_b44.c            | compress_b44_impl                                      |  168.0000 |           1.0000 |     10.0000 |    0.0181 |
| assimp/assimp                     | code/AssetLib/glTF/glTFAsset.h                | glTF::LazyDict::WriteObjects                           |    1.0000 |           0.0000 |     -1.0000 |    0.0180 |
| assimp/assimp                     | code/Common/BaseImporter.cpp                  | BaseImporter::ReadFile                                 |   37.0000 |           0.0000 |     -1.0000 |    0.0175 |
| file/file                         | src/apprentice.c                              | file_apprentice                                        |   78.0000 |           1.0000 |      2.0000 |    0.0158 |
| assimp/assimp                     | include/assimp/Exporter.hpp                   | Exporter::ExportToBlob                                 |    4.0000 |           1.0000 |      1.0000 |    0.0155 |
| mm2/Little-CMS                    | src/cmsnamed.c                                | cmsMLUgetASCII                                         |   45.0000 |           1.0000 |      2.0000 |    0.0145 |
| file/file                         | src/magic.c                                   | magic_buffer                                           |   16.0000 |           1.0000 |      1.0000 |    0.0130 |
| assimp/assimp                     | code/AssetLib/MD5/MD5Loader.cpp               | MD5Importer::LoadMD5MeshFile                           |  217.0000 |           0.0000 |     -1.0000 |    0.0129 |
| espeak-ng/espeak-ng               | src/libespeak-ng/translate.c                  | TranslateWord                                          |   68.0000 |           1.0000 |      9.0000 |    0.0127 |
| mm2/Little-CMS                    | src/cmsio0.c                                  | _cmsReadHeader                                         |  134.0000 |           1.0000 |      3.0000 |    0.0123 |
| assimp/assimp                     | include/assimp/Exporter.hpp                   | Exporter::Export                                       |    5.0000 |           0.0000 |     -1.0000 |    0.0121 |
| file/file                         | src/funcs.c                                   | file_buffer                                            |  190.0000 |           1.0000 |      2.0000 |    0.0116 |
| file/file                         | src/cdf.c                                     | cdf_unpack_summary_info                                |   29.0000 |           1.0000 |      6.0000 |    0.0113 |
| mm2/Little-CMS                    | src/cmsplugin.c                               | cmsDeleteContext                                       |   56.0000 |           1.0000 |      1.0000 |    0.0110 |
| espeak-ng/espeak-ng               | src/libespeak-ng/dictionary.c                 | LookupDictList                                         |  133.0000 |           1.0000 |     10.0000 |    0.0105 |
| mm2/Little-CMS                    | src/cmsio0.c                                  | cmsOpenProfileFromFileTHR                              |   26.0000 |           1.0000 |      2.0000 |    0.0102 |
| cisco/openh264                    | codec/decoder/plus/src/welsDecoderExt.cpp     | CWelsDecoder::ReorderPicturesInDisplay                 |   37.0000 |           1.0000 |      4.0000 |    0.0096 |
| mm2/Little-CMS                    | src/cmsio0.c                                  | cmsSaveProfileToIOhandler                              |   53.0000 |           1.0000 |      2.0000 |    0.0094 |
| file/file                         | src/apprentice.c                              | load_1                                                 |   85.0000 |           1.0000 |      5.0000 |    0.0094 |
| mm2/Little-CMS                    | src/cmsxform.c                                | PrecalculatedXFORM                                     |   37.0000 |           0.0000 |     -1.0000 |    0.0084 |
| cisco/openh264                    | codec/decoder/plus/src/welsDecoderExt.cpp     | CWelsDecoder::DecodeFrame2WithCtx                      |  182.0000 |           1.0000 |      3.0000 |    0.0083 |
| mm2/Little-CMS                    | src/cmscgats.c                                | InSymbol                                               |  263.0000 |           1.0000 |      3.0000 |    0.0082 |
| mm2/Little-CMS                    | src/cmsplugin.c                               | cmsCreateContext                                       |   65.0000 |           1.0000 |      1.0000 |    0.0078 |
| assimp/assimp                     | code/AssetLib/FBX/FBXExporter.cpp             | Assimp::ExportSceneFBX                                 |   12.0000 |           0.0000 |     -1.0000 |    0.0078 |
| bellard/quickjs                   | quickjs-libc.c                                | js_printf_internal                                     |  216.0000 |           0.0000 |     -1.0000 |    0.0073 |
| file/file                         | src/softmagic.c                               | mget                                                   |  409.0000 |           1.0000 |      5.0000 |    0.0069 |
| espeak-ng/espeak-ng               | src/libespeak-ng/dictionary.c                 | TranslateRules                                         |  252.0000 |           1.0000 |     10.0000 |    0.0068 |
| bellard/quickjs                   | run-test262.c                                 | eval_buf                                               |  193.0000 |           0.0000 |     -1.0000 |    0.0068 |
| mm2/Little-CMS                    | src/cmsxform.c                                | CachedXFORMGamutCheck                                  |   53.0000 |           0.0000 |     -1.0000 |    0.0067 |
| bellard/quickjs                   | run-test262.c                                 | run_test                                               |  240.0000 |           0.0000 |     -1.0000 |    0.0066 |
| VirusTotal/yara                   | libyara/exec.c                                | yr_execute_code                                        | 2009.0000 |           1.0000 |      3.0000 |    0.0059 |
| bellard/quickjs                   | libregexp.c                                   | re_parse_captures                                      |   55.0000 |           1.0000 |      5.0000 |    0.0058 |
| curl/curl                         | lib/url.c                                     | url_find_or_create_conn                                |  197.0000 |           1.0000 |      7.0000 |    0.0055 |
| bellard/quickjs                   | libregexp.c                                   | re_parse_nested_class                                  |  156.0000 |           1.0000 |      6.0000 |    0.0054 |
| bellard/quickjs                   | libregexp.c                                   | re_parse_term                                          |  526.0000 |           1.0000 |      4.0000 |    0.0053 |
| espeak-ng/espeak-ng               | src/libespeak-ng/translate.c                  | SetAlternateTranslator                                 |   28.0000 |           1.0000 |     10.0000 |    0.0050 |
| mruby/mruby                       | src/vm.c                                      | mrb_vm_exec                                            | 1560.0000 |           1.0000 |      6.0000 |    0.0050 |
| file/file                         | src/apprentice.c                              | getvalue                                               |  128.0000 |           1.0000 |      7.0000 |    0.0048 |
| file/file                         | src/softmagic.c                               | file_softmagic                                         |   37.0000 |           1.0000 |      3.0000 |    0.0046 |
| file/file                         | src/magic.c                                   | file_or_fd                                             |  127.0000 |           1.0000 |      2.0000 |    0.0044 |
| espeak-ng/espeak-ng               | src/libespeak-ng/numbers.c                    | TranslateNumber_1                                      |  395.0000 |           1.0000 |     12.0000 |    0.0040 |
| file/file                         | src/compress.c                                | file_zmagic                                            |  109.0000 |           1.0000 |      3.0000 |    0.0039 |
| bellard/quickjs                   | libregexp.c                                   | re_parse_alternative                                   |   33.0000 |           1.0000 |      3.0000 |    0.0039 |
| bellard/quickjs                   | libregexp.c                                   | lre_compile                                            |   93.0000 |           1.0000 |      1.0000 |    0.0037 |
| VirusTotal/yara                   | libyara/arena.c                               | yr_arena_allocate_struct                               |   31.0000 |           1.0000 |      3.0000 |    0.0037 |
| bellard/quickjs                   | quickjs-libc.c                                | js_std_urlGet                                          |  155.0000 |           0.0000 |     -1.0000 |    0.0036 |
| bellard/quickjs                   | run-test262.c                                 | main                                                   |  306.0000 |           0.0000 |     -1.0000 |    0.0035 |
| VirusTotal/yara                   | libyara/arena.c                               | _yr_arena_allocate_memory                              |   86.0000 |           1.0000 |      4.0000 |    0.0034 |
| cisco/openh264                    | codec/decoder/core/src/decoder_core.cpp       | WelsDec::DecodeCurrentAccessUnit                       |  401.0000 |           1.0000 |      6.0000 |    0.0033 |
| curl/curl                         | lib/connect.c                                 | Curl_conn_connect                                      |  121.0000 |           1.0000 |      6.0000 |    0.0033 |
| VirusTotal/yara                   | libyara/arena.c                               | yr_arena_load_stream                                   |  223.0000 |           0.0000 |     -1.0000 |    0.0033 |
| cisco/openh264                    | codec/decoder/core/src/decoder.cpp            | WelsDec::WelsDecodeBs                                  |  197.0000 |           1.0000 |      4.0000 |    0.0032 |
| espeak-ng/espeak-ng               | src/libespeak-ng/dictionary.c                 | SetWordStress                                          |  524.0000 |           1.0000 |     11.0000 |    0.0032 |
| curl/curl                         | lib/easy.c                                    | easy_transfer                                          |  726.0000 |           0.0000 |     -1.0000 |    0.0031 |
| VirusTotal/yara                   | libyara/modules/dotnet/dotnet.c               | parse_signature_type                                   |  377.0000 |           0.0000 |     -1.0000 |    0.0031 |
| espeak-ng/espeak-ng               | src/libespeak-ng/dictionary.c                 | MatchRule                                              |  595.0000 |           1.0000 |     11.0000 |    0.0029 |
| cisco/openh264                    | codec/decoder/plus/src/welsDecoderExt.cpp     | CWelsDecoder::DecodeFrame2                             |    7.0000 |           1.0000 |      2.0000 |    0.0028 |
| VirusTotal/yara                   | libyara/modules/pe/pe.c                       | pe_parse_delayed_imports                               |  214.0000 |           0.0000 |     -1.0000 |    0.0026 |
| curl/curl                         | lib/http.c                                    | output_auth_headers                                    |  126.0000 |           0.0000 |     -1.0000 |    0.0026 |
| curl/curl                         | lib/http.c                                    | Curl_http_follow                                       |  240.0000 |           0.0000 |     -1.0000 |    0.0026 |
| VirusTotal/yara                   | libyara/arena.c                               | yr_arena_write_data                                    |   23.0000 |           1.0000 |      3.0000 |    0.0026 |
| VirusTotal/yara                   | libyara/grammar.c                             | yydestruct                                             |  127.0000 |           1.0000 |      4.0000 |    0.0024 |
| curl/curl                         | lib/multi.c                                   | multi_runsingle                                        |  169.0000 |           1.0000 |      4.0000 |    0.0024 |
| curl/curl                         | lib/ftp.c                                     | ftp_pp_statemachine                                    |  320.0000 |           0.0000 |     -1.0000 |    0.0024 |
| VirusTotal/yara                   | libyara/modules/dotnet/dotnet.c               | dotnet_parse_tilde_2                                   | 1192.0000 |           0.0000 |     -1.0000 |    0.0022 |
| libjxl/libjxl                     | lib/jxl/decode.cc                             | HandleBoxes                                            |  488.0000 |           1.0000 |      3.0000 |    0.0021 |
| wolfssl/wolfssl                   | wolfcrypt/src/aes.c                           | AesEncrypt_C                                           |  288.0000 |           1.0000 |      7.0000 |    0.0021 |
| openthread/openthread             | src/core/thread/mle.cpp                       | Mle::Restore                                           | 5763.0000 |           0.0000 |     -1.0000 |    0.0020 |
| cisco/openh264                    | codec/encoder/core/src/encoder_ext.cpp        | WelsUninitEncoderExt                                   |   37.0000 |           1.0000 |      2.0000 |    0.0020 |
| cisco/openh264                    | codec/decoder/plus/src/welsDecoderExt.cpp     | CWelsDecoder::ParseAccessUnit                          |   43.0000 |           1.0000 |      3.0000 |    0.0020 |
| espeak-ng/espeak-ng               | src/libespeak-ng/translateword.c              | TranslateWord3                                         |  614.0000 |           1.0000 |     10.0000 |    0.0019 |
| espeak-ng/espeak-ng               | src/libespeak-ng/readclause.c                 | DecodeWithPhonemeMode                                  |   13.0000 |           1.0000 |     10.0000 |    0.0019 |
| cisco/openh264                    | codec/encoder/core/src/encoder_ext.cpp        | WelsInitEncoderExt                                     |  100.0000 |           1.0000 |      3.0000 |    0.0017 |
| curl/curl                         | lib/multi.c                                   | multi_perform                                          |   81.0000 |           1.0000 |      3.0000 |    0.0017 |
| curl/curl                         | lib/http2.c                                   | on_header                                              |  177.0000 |           0.0000 |     -1.0000 |    0.0017 |
| cisco/openh264                    | codec/encoder/core/src/encoder_ext.cpp        | WelsEncoderParamAdjust                                 |  296.0000 |           1.0000 |      2.0000 |    0.0016 |
| curl/curl                         | lib/mprintf.c                                 | parsefmt                                               |  205.0000 |           1.0000 |      5.0000 |    0.0015 |
| cisco/openh264                    | codec/decoder/plus/src/welsDecoderExt.cpp     | CWelsDecoder::DecodeFrameNoDelay                       |   39.0000 |           1.0000 |      1.0000 |    0.0015 |
| radare/radare2                    | libr/core/cmd.c                               | r_core_cmd_subst_i                                     | 1272.0000 |           1.0000 |      5.0000 |    0.0014 |
| radare/radare2                    | libr/core/cbin.c                              | bin_info                                               |  280.0000 |           1.0000 |     10.0000 |    0.0013 |
| openthread/openthread             | src/core/net/ip6.cpp                          | Headers::DecompressFrom                                |   46.0000 |           1.0000 |      7.0000 |    0.0012 |
| libjxl/libjxl                     | lib/jxl/dec_frame.cc                          | FrameDecoder::ProcessSections                          |  163.0000 |           1.0000 |      6.0000 |    0.0011 |
| wolfssl/wolfssl                   | src/internal.c                                | Encrypt                                                |  175.0000 |           0.0000 |     -1.0000 |    0.0010 |
| radare/radare2                    | libr/core/core.c                              | r_core_serve                                           |  308.0000 |           1.0000 |      5.0000 |    0.0010 |
| openthread/openthread             | src/core/common/message.cpp                   | MessagePool::Allocate                                  |   31.0000 |           1.0000 |      1.0000 |    0.0010 |
| openthread/openthread             | src/core/common/message.cpp                   | MessagePool::NewBuffer                                 | 1118.0000 |           1.0000 |      2.0000 |    0.0010 |
| libjxl/libjxl                     | lib/jxl/decode_test.cc                        | JXL_BOXES_TEST                                         |  181.0000 |           0.0000 |     -1.0000 |    0.0009 |
| radare/radare2                    | libr/core/cbin.c                              | _print_strings                                         |  250.0000 |           1.0000 |     11.0000 |    0.0009 |
| wolfssl/wolfssl                   | wolfcrypt/src/pkcs7.c                         | wc_PKCS7_EncodeEncryptedData                           |  283.0000 |           0.0000 |     -1.0000 |    0.0009 |
| harfbuzz/harfbuzz                 | src/hb-gpu-draw.cc                            | hb_gpu_draw_encode                                     |  434.0000 |           1.0000 |      1.0000 |    0.0009 |
| radare/radare2                    | libr/core/visual.c                            | r_core_visual_cmd                                      | 1244.0000 |           0.0000 |     -1.0000 |    0.0009 |
| wolfssl/wolfssl                   | wolfcrypt/src/aes.c                           | AesDecrypt_C                                           |  247.0000 |           1.0000 |      8.0000 |    0.0009 |
| libjxl/libjxl                     | lib/jxl/decode_to_jpeg.cc                     | JxlToJpegDecoder::Process                              |   64.0000 |           1.0000 |      4.0000 |    0.0009 |
| wolfssl/wolfssl                   | src/tls13.c                                   | SetupPskKey                                            |  251.0000 |           0.0000 |     -1.0000 |    0.0008 |
| unicorn-engine/unicorn            | qemu/target/i386/unicorn.c                    | reg_read                                               |  865.0000 |           1.0000 |      3.0000 |    0.0008 |
| radare/radare2                    | libr/core/cbin.c                              | r_core_bin_info                                        |  132.0000 |           1.0000 |      9.0000 |    0.0008 |
| unicorn-engine/unicorn            | qemu/target/arm/unicorn_aarch64.c             | reg_write                                              |  144.0000 |           1.0000 |      3.0000 |    0.0008 |
| unicorn-engine/unicorn            | qemu/target/arm/unicorn_arm.c                 | reg_write                                              |  206.0000 |           1.0000 |      3.0000 |    0.0008 |
| libjxl/libjxl                     | lib/jxl/decode.cc                             | jxl::JxlDecoderProcessCodestream                       |  349.0000 |           1.0000 |      4.0000 |    0.0008 |
| libjxl/libjxl                     | lib/jxl/encode.cc                             | JxlEncoder::ProcessOneEnqueuedInput                    |  398.0000 |           1.0000 |      4.0000 |    0.0008 |
| radare/radare2                    | libr/core/cbin.c                              | bin_relocs                                             |  234.0000 |           1.0000 |     10.0000 |    0.0008 |
| wolfssl/wolfssl                   | wolfcrypt/src/ecc.c                           | _ecc_projective_add_point                              |  357.0000 |           1.0000 |     10.0000 |    0.0008 |
| libjxl/libjxl                     | lib/jxl/decode.cc                             | JxlDecoderProcessInput                                 |   50.0000 |           1.0000 |      2.0000 |    0.0007 |
| wolfssl/wolfssl                   | wolfcrypt/src/pkcs7.c                         | wc_PKCS7_DecodeAuthEnvelopedData                       |  790.0000 |           0.0000 |     -1.0000 |    0.0007 |
| radare/radare2                    | libr/core/cmd_print.inc.c                     | cmd_print                                              | 1759.0000 |           0.0000 |     -1.0000 |    0.0007 |
| wolfssl/wolfssl                   | wolfcrypt/src/aes.c                           | AesSetKey_C                                            |  216.0000 |           0.0000 |     -1.0000 |    0.0007 |
| radare/radare2                    | libr/core/cbin.c                              | bin_classes                                            |  396.0000 |           1.0000 |     10.0000 |    0.0007 |
| radare/radare2                    | libr/core/cbin.c                              | bin_symbols                                            |  379.0000 |           1.0000 |     10.0000 |    0.0007 |
| libjxl/libjxl                     | lib/extras/dec/apng.cc                        | jxl::extras::DecodeImageAPNG                           |  505.0000 |           1.0000 |      5.0000 |    0.0007 |
| wolfssl/wolfssl                   | wolfcrypt/src/pkcs7.c                         | wc_PKCS7_EncodeAuthEnvelopedData                       |  568.0000 |           0.0000 |     -1.0000 |    0.0007 |
| mruby/mruby                       | mrbgems/mruby-compiler/src/codegen.c          | codegen                                                | 2102.0000 |           1.0000 |     10.0000 |    0.0007 |
| wolfssl/wolfssl                   | wolfcrypt/src/pkcs7.c                         | wc_PKCS7_DecryptKtri                                   |  524.0000 |           0.0000 |     -1.0000 |    0.0007 |
| libjxl/libjxl                     | lib/jxl/enc_frame.cc                          | jxl::ComputeJPEGTranscodingData                        |  347.0000 |           1.0000 |      8.0000 |    0.0007 |
| mruby/mruby                       | mrbgems/mruby-regexp/src/re_exec.c            | pike_vm                                                |  218.0000 |           0.0000 |     -1.0000 |    0.0006 |
| mruby/mruby                       | mrbgems/mruby-compiler/src/codegen.c          | codegen_pattern                                        |  694.0000 |           1.0000 |     11.0000 |    0.0006 |
| unicorn-engine/unicorn            | qemu/target/i386/translate.c                  | disas_insn                                             | 4409.0000 |           0.0000 |     -1.0000 |    0.0006 |
| mruby/mruby                       | mrbgems/mruby-sprintf/src/sprintf.c           | mrb_str_format                                         |  859.0000 |           0.0000 |     -1.0000 |    0.0006 |
| mruby/mruby                       | mrbgems/mruby-bigint/core/bigint.c            | mpz_mul                                                |  150.0000 |           1.0000 |     10.0000 |    0.0006 |
| harfbuzz/harfbuzz                 | src/hb-aat-layout-common.hh                   | AAT::StateTableDriver::drive                           |  161.0000 |           1.0000 |      8.0000 |    0.0006 |
| unicorn-engine/unicorn            | qemu/target/i386/unicorn.c                    | reg_write                                              |  908.0000 |           1.0000 |      3.0000 |    0.0006 |
| mruby/mruby                       | mrbgems/mruby-regexp/src/re_compile.c         | compile_atom                                           |  267.0000 |           0.0000 |     -1.0000 |    0.0006 |
| libjxl/libjxl                     | lib/jxl/enc_frame.cc                          | jxl::EncodeFrameStreaming                              |  260.0000 |           1.0000 |      6.0000 |    0.0006 |
| unicorn-engine/unicorn            | qemu/target/arm/unicorn_arm.c                 | reg_read                                               |  153.0000 |           1.0000 |      3.0000 |    0.0006 |
| openthread/openthread             | tools/spi-hdlc-adapter/spi-hdlc-adapter.c     | main                                                   |  561.0000 |           0.0000 |     -1.0000 |    0.0005 |
| unicorn-engine/unicorn            | uc.c                                          | uc_reg_write_batch                                     |   29.0000 |           0.0000 |     -1.0000 |    0.0005 |
| harfbuzz/harfbuzz                 | src/hb-vector-paint.cc                        | hb_vector_paint_create_or_fail                         |   25.0000 |           1.0000 |      2.0000 |    0.0005 |
| unicorn-engine/unicorn            | qemu/target/arm/unicorn_aarch64.c             | reg_read                                               |  142.0000 |           1.0000 |      3.0000 |    0.0005 |
| harfbuzz/harfbuzz                 | src/hb-vector-draw.cc                         | hb_vector_draw_create_or_fail                          |   21.0000 |           1.0000 |      2.0000 |    0.0005 |
| mruby/mruby                       | src/class.c                                   | get_args_v                                             |  414.0000 |           0.0000 |     -1.0000 |    0.0005 |
| openthread/openthread             | src/core/border_router/rx_ra_tracker.cpp      | RxRaTracker::AllocateEntry                             | 1293.0000 |           1.0000 |      4.0000 |    0.0005 |
| harfbuzz/harfbuzz                 | src/hb-raster-draw.cc                         | hb_raster_draw_render                                  |  149.0000 |           1.0000 |      1.0000 |    0.0005 |
| openthread/openthread             | src/core/thread/network_data.cpp              | NetworkData::Iterate                                   |  176.0000 |           1.0000 |      5.0000 |    0.0005 |
| unicorn-engine/unicorn            | qemu/tcg/tcg.c                                | tcg_reg_alloc_op                                       |  187.0000 |           1.0000 |      9.0000 |    0.0005 |
| unicorn-engine/unicorn            | uc.c                                          | uc_mem_unmap                                           |   70.0000 |           0.0000 |     -1.0000 |    0.0005 |
| fluent/fluent-bit                 | lib/jsmn/jsmn.h                               | jsmn_parse                                             |  186.0000 |           1.0000 |      3.0000 |    0.0004 |
| mruby/mruby                       | mrbgems/mruby-compiler/src/codegen.c          | lambda_body                                            |  355.0000 |           1.0000 |     11.0000 |    0.0004 |
| mruby/mruby                       | mrbgems/mruby-compiler/src/codegen.c          | gen_call                                               |  131.0000 |           1.0000 |     11.0000 |    0.0004 |
| harfbuzz/harfbuzz                 | src/hb-ot-layout-gsubgpos.hh                  | apply                                                  | 1561.0000 |           1.0000 |      7.0000 |    0.0004 |
| openthread/openthread             | src/core/net/dnssd_server.cpp                 | Server::ResolveByProxy                                 | 1381.0000 |           1.0000 |      9.0000 |    0.0004 |
| fluent/fluent-bit                 | lib/cfl/src/cfl_sds.c                         | cfl_sds_destroy                                        |   11.0000 |           1.0000 |      3.0000 |    0.0004 |
| fluent/fluent-bit                 | lib/cmetrics/src/cmt_cat.c                    | cmt_cat_copy_map                                       |   90.0000 |           1.0000 |     11.0000 |    0.0004 |
| harfbuzz/harfbuzz                 | src/hb-raster-draw.cc                         | sweep_row_to_alpha                                     |  106.0000 |           1.0000 |      2.0000 |    0.0004 |
| harfbuzz/harfbuzz                 | src/hb-raster-paint.cc                        | hb_raster_paint_finalize_path_clip                     |  128.0000 |           0.0000 |     -1.0000 |    0.0004 |
| openthread/openthread             | src/core/thread/mesh_forwarder_ftd.cpp        | MeshForwarder::HandleResolved                          |   36.0000 |           1.0000 |      6.0000 |    0.0004 |
| fluent/fluent-bit                 | src/flb_config.c                              | flb_config_set_property                                |  458.0000 |           1.0000 |      1.0000 |    0.0004 |
| openthread/openthread             | src/core/net/ip6.cpp                          | Ip6::HandleExtensionHeaders                            |   47.0000 |           1.0000 |      4.0000 |    0.0004 |
| harfbuzz/harfbuzz                 | src/hb-raster-draw.cc                         | cell_add                                               |   26.0000 |           1.0000 |      3.0000 |    0.0004 |
| harfbuzz/harfbuzz                 | src/hb-raster-paint.cc                        | hb_raster_paint_render                                 |   29.0000 |           1.0000 |      1.0000 |    0.0004 |
| fluent/fluent-bit                 | lib/onigmo/regcomp.c                          | optimize_node_left                                     |  352.0000 |           1.0000 |      6.0000 |    0.0004 |
| fluent/fluent-bit                 | lib/cmetrics/src/cmt_counter.c                | cmt_counter_destroy                                    |   11.0000 |           1.0000 |      2.0000 |    0.0004 |
| fluent/fluent-bit                 | lib/onigmo/regparse.c                         | parse_exp                                              |  377.0000 |           1.0000 |      9.0000 |    0.0003 |
| fluent/fluent-bit                 | lib/cmetrics/src/cmt_untyped.c                | cmt_untyped_destroy                                    |   11.0000 |           1.0000 |      2.0000 |    0.0003 |
| fluent/fluent-bit                 | lib/cmetrics/src/cmt_gauge.c                  | cmt_gauge_create                                       |   55.0000 |           1.0000 |      6.0000 |    0.0003 |
| fluent/fluent-bit                 | lib/cmetrics/src/cmt_mpack_utils.c            | cmt_mpack_unpack_map                                   |   68.0000 |           1.0000 |      3.0000 |    0.0003 |
