# Rediscovering known bugs: mm2/Little-CMS

Each known OSS-Fuzz bug is fuzzed on the version just before its fix: 3 trials x 600s per arm, same harness and seeds in every arm. 'Forecast' aims libFuzzer (-focus_function) at the top forecast functions from before the fix (up to 5, budget split evenly, shared corpus), skipping functions every seed input already runs; 'oracle' aims at the bug's own crash frame (an upper bound). libFuzzer runs in fork mode and keeps going after crashes, so shallow bugs in old versions do not end a trial. 'loop' is the closed loop: 60-second focused slices over the top forecast functions, each slice given to the function where a crash is still most likely after the fuzzing evidence so far.

| arm | trials | rediscovered | other crash kinds | rate |
|---|---|---|---|---|
| none | 42 | 2 | 28.0 | 5% |
| forecast | 42 | 0 | 30.0 | 0% |
| oracle | 42 | 1 | 27.0 | 2% |
| loop | 42 | 0 | 29.0 | 0% |

Distinct bugs rediscovered at least once: none 1, forecast 0, oracle 1, loop 0 (of 14 bugs run).

## Per bug

- OSV-2022-615 (2022-07-23, Heap-buffer-overflow READ 2, TetrahedralInterp16 <- cmsPipelineEval16 <- FixWhiteMisalignment): harness cms_postscript_fuzzer; forecast focus `_cmsHandleExtraChannels | OptimizeByComputingLinearization | _cmsOptimizePipeline | cmsDetectDestinationBlackPoint | OptimizeByResampling`; bug frame rank 21 of 1831 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2022-618 (2022-07-25, Heap-buffer-overflow READ 4, Type_MLU_Write <- SaveTags <- cmsSaveProfileToIOhandler): harness cms_profile_fuzzer; forecast focus `_cmsMLUgetWide`; bug frame rank 42 of 1831 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2022-955 (2023-01-03, Use-of-uninitialized-value, FileWrite <- _cmsWriteUInt16Number <- Type_MLU_Write): harness cms_profile_fuzzer; forecast focus `cmsMLUgetASCII`; bug frame rank 491 of 1841 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2023-1117 (2023-11-05, Heap-buffer-overflow READ 4, cmsMLUsetWide <- Type_Text_Description_Read <- cmsReadTag): harness cms_postscript_fuzzer; forecast focus `TetrahedralInterp16 | _cmsRead15Fixed16Number | FixWhiteMisalignment | PrelinEval16`; bug frame rank 249 of 1858 in forecast. Found: none 2/3, forecast 0/3, oracle 1/3, loop 0/3
- OSV-2023-1164 (2024-04-11, Heap-buffer-overflow READ 4, WriteCLUT <- cmsGetPostScriptColorResource <- cmsGetPostScriptCRD): harness cms_postscript_fuzzer; forecast focus `cmsSignalError | Type_MLU_Read | Type_Text_Description_Read | _cmsRead15Fixed16Number`; bug frame rank 178 of 1878 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2024-267 (2024-04-16, Heap-buffer-overflow WRITE 8, SetDataFormat <- ParseIT8 <- cmsIT8LoadFromMem): harness cmsIT8_load_fuzzer; forecast focus `InSymbol | AddToList | cmsIT8SaveToFile | cmsIT8GetProperty | cmsstrcasecmp`; bug frame rank 45 of 1878 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2024-655 (2024-07-15, Stack-buffer-overflow READ 1, UnrollChunkyBytes <- CachedXFORM <- cmsDoTransform): harness cms_transform_fuzzer; forecast focus `CachedXFORM | PrecalculatedXFORM`; bug frame rank 6 of 1878 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2022-638 (2022-07-26, Use-of-uninitialized-value, ComputeConversion <- DefaultICCintents <- _cmsLinkProfiles): harness cms_postscript_fuzzer; forecast focus `_cmsHandleExtraChannels | OptimizeByComputingLinearization | _cmsOptimizePipeline | cmsDetectDestinationBlackPoint | OptimizeByResampling`; bug frame rank 39 of 1831 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2022-626 (2022-08-12, Heap-buffer-overflow READ 2, Write16bitTables <- Type_LUT16_Write <- SaveTags): harness cms_profile_fuzzer; forecast focus `_cmsMLUgetWide`; bug frame rank 42 of 1831 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2022-647 (2022-08-25, Heap-use-after-free READ 4, cmsFreeNamedColorList <- Type_NamedColor_Free <- cmsCloseProfile): harness cms_postscript_fuzzer; forecast focus `_cmsHandleExtraChannels | OptimizeByComputingLinearization | _cmsOptimizePipeline | cmsDetectDestinationBlackPoint | OptimizeByResampling`; bug frame rank 248 of 1831 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2022-798 (2022-08-27, Heap-use-after-free READ 8, cmsFreeNamedColorList <- Type_NamedColor_Free <- cmsCloseProfile): harness cms_postscript_fuzzer; forecast focus `_cmsHandleExtraChannels | OptimizeByComputingLinearization | _cmsOptimizePipeline | cmsDetectDestinationBlackPoint | OptimizeByResampling`; bug frame rank 248 of 1831 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2022-804 (2022-08-31, Heap-buffer-overflow READ 8, _cmsMAT3per <- OptimizeMatrixShaper <- _cmsOptimizePipeline): harness cms_postscript_fuzzer; forecast focus `_cmsHandleExtraChannels | OptimizeByComputingLinearization | _cmsOptimizePipeline | cmsDetectDestinationBlackPoint | OptimizeByResampling`; bug frame rank 9 of 1831 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2022-874 (2022-11-27, UNKNOWN WRITE, from8to16 <- _cmsHandleExtraChannels <- CachedXFORM): harness cms_postscript_fuzzer; forecast focus `cmsCreateXYZProfileTHR | cmsDoTransform | cmsCreateTransformTHR | cmsCreateLab2ProfileTHR | cmsDeleteTransform`; bug frame rank 76 of 1841 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2022-843 (2022-12-01, Heap-buffer-overflow READ 8, _cmsMAT3per <- OptimizeMatrixShaper <- _cmsOptimizePipeline): harness cms_postscript_fuzzer; forecast focus `cmsCreateXYZProfileTHR | cmsDoTransform | cmsCreateTransformTHR | cmsCreateLab2ProfileTHR | cmsDeleteTransform`; bug frame rank 35 of 1841 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3

Skipped (no harness's seeds reach the crash state): OSV-2023-1124
