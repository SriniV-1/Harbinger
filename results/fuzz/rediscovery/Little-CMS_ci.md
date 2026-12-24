# Rediscovering known bugs: mm2/Little-CMS

Each known OSS-Fuzz bug is fuzzed on the version just before its fix: 6 trials x 1800s per arm, same harness and seeds in every arm. 'Forecast' aims libFuzzer (-focus_function) at the top forecast functions from before the fix (up to 5, budget split evenly, shared corpus), skipping functions every seed input already runs; 'oracle' aims at the bug's own crash frame (an upper bound). libFuzzer runs in fork mode and keeps going after crashes, so shallow bugs in old versions do not end a trial. 'loop' is the closed loop: 60-second focused slices over the top forecast functions, each slice given to the function where a crash is still most likely after the fuzzing evidence so far. 'hybrid' alternates plain slices (half the time) with the forecast arm's aimed slices on one corpus. 'afl' is plain AFL++ with CmpLog (one process); 'afl2' two AFL++ processes sharing a queue; 'afl_aim' AFL++ plus libFuzzer slices aimed at the forecast (two processes), sharing inputs both ways.

| arm | trials | rediscovered | other crash kinds | rate |
|---|---|---|---|---|
| none | 45 | 3 | 38.0 | 7% |
| afl | 45 | 9 | 93.0 | 20% |
| afl_all | 90 | 15 | 561.0 | 17% |
| afl_pick | 90 | 13 | 532.0 | 14% |
| afl_loop | 90 | 6 | 388.0 | 7% |
| afl_adapt | 90 | 16 | 685.0 | 18% |
| afl_adapt_grow | 84 | 10 | 488.0 | 12% |
| afl_rr | 90 | 14 | 689.0 | 16% |
| afl_rr_pick | 90 | 10 | 674.0 | 11% |
| afl2 | 45 | 6 | 87.0 | 13% |
| afl_aim | 39 | 2 | 62.0 | 5% |
| forecast | 39 | 2 | 43.0 | 5% |
| hybrid | 39 | 3 | 39.0 | 8% |
| oracle | 45 | 2 | 29.0 | 4% |
| loop | 45 | 1 | 43.0 | 2% |

Distinct bugs rediscovered at least once: none 1, afl 4, afl_all 4, afl_pick 4, afl_loop 2, afl_adapt 4, afl_adapt_grow 3, afl_rr 3, afl_rr_pick 2, afl2 3, afl_aim 1, forecast 2, hybrid 1, oracle 1, loop 1 (of 15 bugs run).

## How close each approach got

Share of the fuzzer's final inputs that run the buggy function (higher = closer to the bug), mean over bugs; then, bug by bug, how often the approach beat plain fuzzing.

| arm | mean closeness | bugs closer than none | bugs further | sign-test p |
|---|---|---|---|---|
| none | 0.134 | - | - | - |
| afl | 0.326 | 15 | 0 | 0.00 |
| afl_all | 0.276 | 15 | 0 | 0.00 |
| afl_pick | 0.286 | 15 | 0 | 0.00 |
| afl_loop | 0.231 | 11 | 1 | 0.01 |
| afl_adapt | 0.260 | 13 | 2 | 0.01 |
| afl_adapt_grow | 0.268 | 12 | 2 | 0.01 |
| afl_rr | 0.276 | 14 | 1 | 0.00 |
| afl_rr_pick | 0.272 | 13 | 2 | 0.01 |
| afl2 | 0.304 | 14 | 0 | 0.00 |
| afl_aim | 0.284 | 11 | 2 | 0.02 |
| forecast | 0.201 | 11 | 2 | 0.02 |
| hybrid | 0.193 | 11 | 2 | 0.02 |
| oracle | 0.225 | 13 | 2 | 0.01 |
| loop | 0.223 | 13 | 2 | 0.01 |

## Per bug

- OSV-2024-655 (2024-07-15, Stack-buffer-overflow READ 1, UnrollChunkyBytes <- CachedXFORM <- cmsDoTransform): harness cms_transform_fuzzer; forecast focus `CachedXFORM | PrecalculatedXFORM`; bug frame rank 6 of 1878 in forecast. Found: none 0/3, afl 0/3, afl_all 0/6, afl_pick 0/6, afl_loop 0/6, afl_adapt 0/6, afl_adapt_grow 0/6, afl_rr 0/6, afl_rr_pick 0/6, afl2 0/3, afl_aim 0/3, forecast 0/3, hybrid 0/3, oracle 0/3, loop 0/3
- OSV-2023-1164 (2024-04-11, Heap-buffer-overflow READ 4, WriteCLUT <- cmsGetPostScriptColorResource <- cmsGetPostScriptCRD): harness cms_postscript_fuzzer; forecast focus `cmsSignalError | Type_MLU_Read | Type_Text_Description_Read | _cmsRead15Fixed16Number`; bug frame rank 178 of 1878 in forecast. Found: none 0/3, afl 0/3, afl_all 0/6, afl_pick 1/6, afl_loop 0/6, afl_adapt 0/6, afl_adapt_grow 0/6, afl_rr 0/6, afl_rr_pick 0/6, afl2 0/3, afl_aim 0/3, forecast 0/3, hybrid 0/3, oracle 0/3, loop 0/3
- OSV-2022-647 (2022-08-25, Heap-use-after-free READ 4, cmsFreeNamedColorList <- Type_NamedColor_Free <- cmsCloseProfile): harness cms_postscript_fuzzer; forecast focus `_cmsHandleExtraChannels | OptimizeByComputingLinearization | _cmsOptimizePipeline | cmsDetectDestinationBlackPoint | OptimizeByResampling | FixWhiteMisalignment | OptimizeByJoiningCurves | cmsSignalError | cmsDetectBlackPoint`; bug frame rank 248 of 1831 in forecast. Found: none 0/3, afl 0/3, afl_all 0/6, afl_pick 0/6, afl_loop 0/6, afl_adapt 0/6, afl_adapt_grow 0/6, afl_rr 0/6, afl_rr_pick 0/6, afl2 0/3, afl_aim 0/3, forecast 0/3, hybrid 0/3, oracle 0/3, loop 0/3
- OSV-2022-804 (2022-08-31, Heap-buffer-overflow READ 8, _cmsMAT3per <- OptimizeMatrixShaper <- _cmsOptimizePipeline): harness cms_postscript_fuzzer; forecast focus `_cmsHandleExtraChannels | OptimizeByComputingLinearization | _cmsOptimizePipeline | cmsDetectDestinationBlackPoint | OptimizeByResampling | FixWhiteMisalignment | OptimizeByJoiningCurves | cmsSignalError | cmsDetectBlackPoint`; bug frame rank 9 of 1831 in forecast. Found: none 0/3, afl 0/3, afl_all 0/6, afl_pick 0/6, afl_loop 0/6, afl_adapt 0/6, afl_adapt_grow 0/6, afl_rr 0/6, afl_rr_pick 0/6, afl2 0/3, afl_aim 0/3, forecast 0/3, hybrid 0/3, oracle 0/3, loop 0/3
- OSV-2022-874 (2022-11-27, UNKNOWN WRITE, from8to16 <- _cmsHandleExtraChannels <- CachedXFORM): harness cms_postscript_fuzzer; forecast focus `cmsCreateXYZProfileTHR | cmsDoTransform | cmsCreateTransformTHR | cmsCreateLab2ProfileTHR | cmsDeleteTransform | BlackPreservingKPlaneIntents | PrelinEval16 | AllocEmptyTransform | _cmsOptimizePipeline`; bug frame rank 76 of 1841 in forecast. Found: none 0/3, afl 0/3, afl_all 0/6, afl_pick 0/6, afl_loop 0/6, afl_adapt 0/6, afl_adapt_grow 0/6, afl_rr 0/6, afl_rr_pick 0/6, afl2 0/3, afl_aim 0/3, forecast 0/3, hybrid 0/3, oracle 0/3, loop 0/3
- OSV-2022-629 (2022-07-26, Heap-buffer-overflow READ 2, TetrahedralInterp16 <- PrelinEval16 <- cmsPipelineEval16): harness cms_postscript_fuzzer; forecast focus `_cmsHandleExtraChannels | OptimizeByComputingLinearization | _cmsOptimizePipeline | cmsDetectDestinationBlackPoint | OptimizeByResampling | FixWhiteMisalignment | OptimizeByJoiningCurves | cmsCreateExtendedTransform | cmsSignalError | cmsDetectBlackPoint`; bug frame rank 44 of 1831 in forecast. Found: none 0/3, afl 2/3, afl_all 2/6, afl_pick 1/6, afl_loop 0/6, afl_adapt 1/6, afl_adapt_grow 1/6, afl_rr 2/6, afl_rr_pick 0/6, afl2 1/3, afl_aim 0/3, forecast 0/3, hybrid 0/3, oracle 0/3, loop 0/3
- OSV-2024-267 (2024-04-16, Heap-buffer-overflow WRITE 8, SetDataFormat <- ParseIT8 <- cmsIT8LoadFromMem): harness cmsIT8_load_fuzzer; forecast focus `InSymbol | AddToList | cmsIT8SaveToFile | cmsIT8GetProperty | cmsstrcasecmp`; bug frame rank 45 of 1878 in forecast. Found: none 0/3, afl 0/3, afl_all 0/6, afl_pick 0/6, afl_loop 0/6, afl_adapt 0/6, afl_adapt_grow 0/6, afl_rr 0/6, afl_rr_pick 0/6, afl2 0/3, afl_aim 0/3, forecast 0/3, hybrid 0/3, oracle 0/3, loop 0/3
- OSV-2023-1117 (2023-11-05, Heap-buffer-overflow READ 4, cmsMLUsetWide <- Type_Text_Description_Read <- cmsReadTag): harness cms_postscript_fuzzer; forecast focus `TetrahedralInterp16 | _cmsRead15Fixed16Number`; bug frame rank 249 of 1858 in forecast. Found: none 3/3, afl 3/3, afl_all 6/6, afl_pick 5/6, afl_loop 5/6, afl_adapt 6/6, afl_adapt_grow 6/6, afl_rr 6/6, afl_rr_pick 6/6, afl2 2/3, afl_aim 2/3, forecast 1/3, hybrid 3/3, oracle 2/3, loop 0/3
- OSV-2022-798 (2022-08-27, Heap-use-after-free READ 8, cmsFreeNamedColorList <- Type_NamedColor_Free <- cmsCloseProfile): harness cms_postscript_fuzzer; forecast focus `_cmsHandleExtraChannels | OptimizeByComputingLinearization | _cmsOptimizePipeline | cmsDetectDestinationBlackPoint | OptimizeByResampling | FixWhiteMisalignment | OptimizeByJoiningCurves | cmsSignalError | cmsDetectBlackPoint`; bug frame rank 248 of 1831 in forecast. Found: none 0/3, afl 0/3, afl_all 0/6, afl_pick 0/6, afl_loop 0/6, afl_adapt 0/6, afl_adapt_grow 0/6, afl_rr 0/6, afl_rr_pick 0/6, afl2 0/3, afl_aim 0/3, forecast 0/3, hybrid 0/3, oracle 0/3, loop 0/3
- OSV-2022-615 (2022-07-23, Heap-buffer-overflow READ 2, TetrahedralInterp16 <- cmsPipelineEval16 <- FixWhiteMisalignment): harness cms_postscript_fuzzer; forecast focus `_cmsHandleExtraChannels | OptimizeByComputingLinearization | _cmsOptimizePipeline | cmsDetectDestinationBlackPoint | OptimizeByResampling | FixWhiteMisalignment | OptimizeByJoiningCurves | cmsCreateExtendedTransform | cmsSignalError | cmsDetectBlackPoint`; bug frame rank 21 of 1831 in forecast. Found: none 0/3, afl 1/3, afl_all 1/6, afl_pick 0/6, afl_loop 1/6, afl_adapt 4/6, afl_adapt_grow 0/6, afl_rr 0/6, afl_rr_pick 0/6, afl2 0/3, afl_aim 0/3, forecast 1/3, hybrid 0/3, oracle 0/3, loop 0/3
- OSV-2022-638 (2022-07-26, Use-of-uninitialized-value, ComputeConversion <- DefaultICCintents <- _cmsLinkProfiles): harness cms_postscript_fuzzer; forecast focus `_cmsHandleExtraChannels | OptimizeByComputingLinearization | _cmsOptimizePipeline | cmsDetectDestinationBlackPoint | OptimizeByResampling | FixWhiteMisalignment | OptimizeByJoiningCurves | cmsCreateExtendedTransform | cmsSignalError | cmsDetectBlackPoint`; bug frame rank 39 of 1831 in forecast. Found: none 0/3, afl 0/3, afl_all 0/6, afl_pick 0/6, afl_loop 0/6, afl_adapt 0/6, afl_rr 0/6, afl_rr_pick 0/6, afl2 0/3, afl_aim 0/3, forecast 0/3, hybrid 0/3, oracle 0/3, loop 0/3
- OSV-2022-626 (2022-08-12, Heap-buffer-overflow READ 2, Write16bitTables <- Type_LUT16_Write <- SaveTags): harness cms_profile_fuzzer; forecast focus `-`; bug frame rank 42 of 1831 in forecast. Found: none 0/3, afl 0/3, afl_all 0/6, afl_pick 0/6, afl_loop 0/6, afl_adapt 0/6, afl_adapt_grow 0/6, afl_rr 0/6, afl_rr_pick 0/6, afl2 0/3, oracle 0/3, loop 0/3
- OSV-2022-955 (2023-01-03, Use-of-uninitialized-value, FileWrite <- _cmsWriteUInt16Number <- Type_MLU_Write): harness cms_profile_fuzzer; forecast focus `cmsMLUgetASCII`; bug frame rank 491 of 1841 in forecast. Found: none 0/3, afl 0/3, afl_all 0/6, afl_pick 0/6, afl_loop 0/6, afl_adapt 0/6, afl_adapt_grow 0/6, afl_rr 0/6, afl_rr_pick 0/6, afl2 0/3, afl_aim 0/3, forecast 0/3, hybrid 0/3, oracle 0/3, loop 0/3
- OSV-2022-843 (2022-12-01, Heap-buffer-overflow READ 8, _cmsMAT3per <- OptimizeMatrixShaper <- _cmsOptimizePipeline): harness cms_postscript_fuzzer; forecast focus `cmsCreateXYZProfileTHR | cmsDoTransform | cmsCreateTransformTHR | cmsCreateLab2ProfileTHR | cmsDeleteTransform | BlackPreservingKPlaneIntents | PrelinEval16 | AllocEmptyTransform | _cmsOptimizePipeline`; bug frame rank 35 of 1841 in forecast. Found: none 0/3, afl 0/3, afl_all 0/6, afl_pick 0/6, afl_loop 0/6, afl_adapt 0/6, afl_adapt_grow 0/6, afl_rr 0/6, afl_rr_pick 0/6, afl2 0/3, afl_aim 0/3, forecast 0/3, hybrid 0/3, oracle 0/3, loop 0/3
- OSV-2022-618 (2022-07-25, Heap-buffer-overflow READ 4, Type_MLU_Write <- SaveTags <- cmsSaveProfileToIOhandler): harness cms_profile_fuzzer; forecast focus `-`; bug frame rank 42 of 1831 in forecast. Found: none 0/3, afl 3/3, afl_all 6/6, afl_pick 6/6, afl_loop 0/6, afl_adapt 5/6, afl_adapt_grow 3/6, afl_rr 6/6, afl_rr_pick 4/6, afl2 3/3, oracle 0/3, loop 1/3

Skipped (no harness's seeds reach the crash state): OSV-2023-1124, OSV-2023-1124, OSV-2023-1124, OSV-2023-1124, OSV-2023-1124
