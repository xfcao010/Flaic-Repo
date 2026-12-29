# FLAIC / ALM 实验复现指南

本仓库包含 FLAIC 与 ALM 两种 FPGA 架构的 VTR 复现流程：VTR 源码、定制 ABC、四个 benchmark 网表目录，以及顶层一键脚本 `run_vtr_results.py`。

## 1. 仓库结构

```
flaic-repo/
├── run_vtr_results.py        # 一键复现脚本（从任意目录运行均可）
├── vtr_FLAIC/                # VTR/MCNC 基准 + FLAIC 架构结果
├── vtr_ALM/                  # VTR/MCNC 基准 + ALM 架构结果
├── koios_FLAIC/              # Koios 基准 + FLAIC 架构结果
├── koios_ALM/                # Koios 基准 + ALM 架构结果
├── abc/                      # FLAIC 定制版 ABC 源码（带 Agdmap）
└── vtr9.0/                   # VTR 9.0 源码、架构 XML、flow 脚本
    └── vtr_flow/scripts/
        ├── run_vtr_flow.py
        ├── blif_pipe.py      # 非流水 BLIF -> 流水 BLIF 转换
        └── {FLAIC,ALM,FLAIC_com,ALM_com}.xml
```

所有路径在 `run_vtr_results.py` 中均按脚本所在目录解析，不依赖当前工作目录。

## 2. 编译 VTR（在仓库内）

### 2.1 安装系统依赖

Ubuntu / Debian 下，在仓库的 `vtr9.0/` 目录执行：

```bash
cd <flaic-repo>/vtr9.0
./install_apt_packages.sh
pip install -r requirements.txt
```

主要依赖：`make`、`cmake`、`build-essential`、`pkg-config`、`bison`、`flex`、`python3-dev`、`python3-venv`、`libreadline-dev`、`clang`、`libboost-*-dev`、`zlib1g-dev` 等。

### 2.2 编译

`vtr9.0/Makefile` 是 CMake 的封装，默认 `release` 构建：

```bash
cd <flaic-repo>/vtr9.0
make -j$(nproc)
```

也可只构建 VPR：`make -j$(nproc) vpr`；调试版用 `make BUILD_TYPE=debug`。

关键产物（均位于仓库内 `vtr9.0/` 下）：

| 路径                                                    | 说明                          |
| ----------------------------------------------------- | --------------------------- |
| `vtr9.0/build/vpr/vpr`                                | 布局布线与时序分析主程序（本流程核心）         |
| `vtr9.0/build/abc/abc`                                | VTR 内嵌 ABC，供完整 flow 的综合阶段使用 |
| `vtr9.0/build/bin/yosys`、`vtr9.0/build/parmys/parmys` | Verilog 前端                  |

`vtr_flow/scripts/python_libs/vtr/paths.py` 按自身所在位置定位这些二进制（同树的 `build/`），因此必须在**本仓库的 `vtr9.0/`** 内编译，不能依赖仓库外的 VTR 安装。编译产物 `vtr9.0/build/` 已在 `.gitignore` 中排除，不进版本库。

### 2.3 FLAIC 定制改动

仓库 `vtr9.0/` 中的 VPR 与 `libarchfpga` 源码已包含 FLAIC 的定制改动（涉及 `vpr/src/base/`、`vpr/src/pack/`、`vpr/src/analytical_place/`、`libs/libarchfpga/src/`），直接编译即可得到实验所需的 `vpr`。

`run_vtr_results.py` 首选 `<flaic-repo>/vtr9.0/vtr_flow/scripts/run_vtr_flow.py`（要求同树 `build/vpr/vpr` 已存在），架构 XML 也固定读取 `<flaic-repo>/vtr9.0/vtr_flow/scripts/`。因此**先在仓库内编译 VTR，再运行一键脚本**，整个复现即可在 `flaic-repo` 内闭环，不依赖仓库外的 VTR 安装。

## 3. 编译 ABC

仓库顶层 `abc/` 附带 `lib_ALM.dsd` 库文件，用于生成/优化 ALM 与 FLAIC 网表。

```bash
cd <flaic-repo>/abc
make -j$(nproc)
```

产物为 `abc/abc`，可用 `./abc -c "version"` 验证（本机为 UC Berkeley ABC 1.01，2025-11-13 编译）。

其他常用目标：

```bash
make libabc.a                    # 静态库
make ABC_USE_PIC=1 libabc.so     # 动态库
make ABC_USE_NO_READLINE=1       # 缺少 readline 时
make ABC_USE_NO_PTHREADS=1       # 缺少 pthread 时
```

`abc/abc` 二进制已在 `.gitignore` 中排除，不进版本库；源码和 `lib_ALM.dsd` 在仓库中。

**与一键复现的关系**：`run_vtr_results.py` 使用 `-start vpr` 跳过 ODIN/PARMYS/ABC 综合阶段，直接以现成 `.abc.blif` / `.abc_pipe.blif` 启动 VPR，因此**只跑复现实验不需要编译 ABC**。只有需要重新从 Verilog 综合出 BLIF 时才需要上述 ABC（以及 VTR 内嵌的 `build/abc/abc`）。

## 4. 四个 benchmark 目录装的是什么

每个 benchmark 一个子目录，按「基准集 × 架构」分成四组：

| 目录             | 基准集             | 数量 | 内容                                                             | 大小       |
| -------------- | --------------- | -- | -------------------------------------------------------------- | -------- |
| `vtr_FLAIC/`   | VTR / MCNC 小型基准 | 22 | 22 个 `.abc.blif` + 22 个 `.abc_pipe.blif` + 21 个 `.parmys.blif` | ~395 MB  |
| `vtr_ALM/`     | 同上              | 22 | 同上                                                             | ~396 MB  |
| `koios_FLAIC/` | Koios / ML 类基准  | 26 | 26 个 `.abc.blif` + 26 个 `.abc_pipe.blif`                       | ~1.21 GB |
| `koios_ALM/`   | 同上              | 26 | 同上                                                             | ~1.20 GB |

VTR 基准列表：`arm_core`、`bgm`、`blob_merge`、`boundtop`、`ch_intrinsics`、`diffeq1`、`diffeq2`、`LU32PEEng`、`LU64PEEng`、`LU8PEEng`、`mcml`、`mkDelayWorker32B`、`mkPktMerge`、`mkSMAdapter4B`、`raygentop`、`sha`、`or1200`、`spree`、`stereovision0` ~ `stereovision3`。

### 网表文件含义

- `<bench>.abc.blif`：**非流水（combinational multiplier）网表**，乘法器为组合逻辑、无 `clk` 端口。
- `<bench>.abc_pipe.blif`：**流水（pipelined multiplier）网表**，通过 `vtr9.0/vtr_flow/scripts/blif_pipe.py` 对非流水版做寄存边界变换得到：主输入及 adder 输入插 `.latch s s_latch`、adder 的 `sumout` 输出插 `.latch s_tmp s`、`multiply` 实例追加 `clk=<clk>` 端口；黑盒 `.model` 定义本身不变。该转换已在全部 22 个 VTR 基准上与现有 `.abc_pipe.blif` 逐项校验一致。
- `<bench>.parmys.blif`：PARMYS（Yosys 前端）输出的原始网表，仅 VTR 基准目录中有，本流程不直接使用。

### 架构 XML 对照

| 配置   | XML                             | multiply 模型                                              |
| ---- | ------------------------------- | -------------------------------------------------------- |
| pipe | `FLAIC.xml` / `ALM.xml`         | `a`/`b`/`out` 带 `clock="clk"`，带 `clk` 时钟端口（时序流水硬核）       |
| orig | `FLAIC_com.xml` / `ALM_com.xml` | `a`/`b` 为 `combinational_sink_ports="out"`，无 `clk`（组合硬核） |

`FLAIC.xml` 与 `ALM.xml` 的差异主要是开关延时与部分 LUT/多路器延时参数（Stratix-10 类 6-LUT 可切分 ALM 结构）；`*_com.xml` 是对应的组合乘法器版本。

### 大文件说明

`koios_FLAIC/dla_like.large/` 与 `koios_ALM/dla_like.large/` 各有 2 个 BLIF（约 115–137 MB），超过 GitHub 单文件 100 MB 上限，已在 `.gitignore` 中排除，**仅保留在虚拟机本地**。当前 `KOIOS_BENCHMARKS` 列表默认不含 `dla_like.large`（25 个 Koios 基准）；若需跑它，把 `"dla_like.large"` 加回 `KOIOS_BENCHMARKS` 即可，文件已齐全。

## 5. 一键执行

```bash
cd <flaic-repo>
python3 run_vtr_results.py
```

每个 benchmark 执行 8 次 VPR（4 种配置 × 2 种架构），共 47 × 8 = 376 次：

| 配置          | BLIF              | XML                             | 线道宽 | 输出文件                                                    |
| ----------- | ----------------- | ------------------------------- | --- | ------------------------------------------------------- |
| pipe + auto | `*.abc_pipe.blif` | `FLAIC.xml` / `ALM.xml`         | 自动  | `vpr_pipe_auto.out`、`report_timing_pipe_auto.setup.rpt` |
| pipe + 300  | `*.abc_pipe.blif` | `FLAIC.xml` / `ALM.xml`         | 300 | `vpr_pipe.out`、`report_timing_pipe.setup.rpt`           |
| orig + 300  | `*.abc.blif`      | `FLAIC_com.xml` / `ALM_com.xml` | 300 | `vpr.out`、`report_timing.setup.rpt`                     |
| orig + auto | `*.abc.blif`      | `FLAIC_com.xml` / `ALM_com.xml` | 自动  | `vpr_auto.out`、`report_timing_auto.setup.rpt`           |

结果直接写回对应 benchmark 目录（与输入 BLIF 同目录）。

### 常用参数

```bash
python3 run_vtr_results.py --dry-run                      # 打印 376 条命令，不实际运行
python3 run_vtr_results.py --suite vtr                    # 只跑 22 个 VTR 基准
python3 run_vtr_results.py --suite koios --benchmark spmv # 指定单个/多个基准
python3 run_vtr_results.py --skip-existing                # 断点续跑，跳过已有成对结果
```

### 运行机制与排错

- 每次 VPR 调用显式指定 `-temp_dir <flaic-repo>/temp`，跑前清空、成功后移走 `vpr.out` 与 `report_timing.setup.rpt`，全部结束后删除 `temp/`。
- 缺失 BLIF 或 XML 会立即报出完整路径；单次 VPR 失败会终止批量并**保留 `temp/`** 供检查。
- 因为共用 `temp/`，不要同时启动多个实例；大规模跑建议配合 `--skip-existing` 分段执行。
- 已验证：`--dry-run` 生成 376 条计划且输入 0 缺失；真实单跑 `vtr_FLAIC/ch_intrinsics`（pipe_auto）与 `vtr_ALM/diffeq2`（orig_300）均 `VPR succeeded` 并正常产出两份报告。
