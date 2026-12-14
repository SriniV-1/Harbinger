# Crash site vs patch site (OSS-Fuzz fixes in the 24-project set)

1223 (vulnerability, fix commit) pairs with a sanitizer crash state and a mapped patch, 24 projects.

|                                                           |   share |
|:----------------------------------------------------------|--------:|
| a crash-state frame is among the patched functions        |   0.391 |
| the top crash frame is patched                            |   0.263 |
| no crash frame is patched (bug fixed away from the crash) |   0.609 |
| patch touches more than one function                      |   0.444 |
| ... and a crash frame singles one out                     |   0.159 |

## By crash type

| kind                       |   fixes |   crash_frame_patched |
|:---------------------------|--------:|----------------------:|
| Heap-buffer-overflow       | 586.000 |                 0.440 |
| UNKNOWN                    | 151.000 |                 0.318 |
| Heap-use-after-free        | 117.000 |                 0.299 |
| Stack-buffer-overflow      | 106.000 |                 0.547 |
| Use-of-uninitialized-value |  85.000 |                 0.318 |
| Segv                       |  52.000 |                 0.173 |
| Heap-double-free           |  30.000 |                 0.300 |
| Global-buffer-overflow     |  19.000 |                 0.474 |
| Negative-size-param        |  18.000 |                 0.278 |
| Index-out-of-bounds        |  12.000 |                 0.083 |
| Invalid-free               |  11.000 |                 0.364 |
| Container-overflow         |   8.000 |                 0.375 |

Labels: when exactly one patched function is a crash frame, it is an automatic root-cause label. Everything else goes to review (`results/labels/packets/`).
