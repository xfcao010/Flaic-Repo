# FLAIC / ALM 实验复现指南

本仓库包含 FLAIC 与 ALM 两种 FPGA 架构的 VTR 复现流程：VTR 源码、定制 ABC、四个 benchmark 网表目录，以及顶层脚本 `run_vtr_results.py`（VPR 一键复现）、`run_abc_results.py`（ABC 阶段复现）与 `collect_vtr_abc_stats.py`（结果汇总统计）。

## 1. 仓库结构

```
flaic-repo/
├── run_vtr_results.py        # VPR 一键复现脚本（从任意目录运行均可）
├── run_abc_results.py        # Yosys/Parmys + ABC 阶段复现脚本
├── collect_vtr_abc_stats.py  # 汇总 abc0.out / vpr*.out 到 Excel
├── benchmarks/verilog/       # 47 个基准的 Verilog 源码 + Koios include 头文件
├── vtr_FLAIC/                # VTR/MCNC 基准 + FLAIC 架构结果
├── vtr_ALM/                  # VTR/MCNC 基准 + ALM 架构结果
├── koios_FLAIC/              # Koios 基准 + FLAIC 架构结果
├── koios_ALM/                # Koios 基准 + ALM 架构结果
├── abc/                      # FLAIC 定制版 ABC 源码（带 Agdmap）
│   ├── lib_all_big.dsd       # FLAIC 映射用 DSD 库
│   └── lib_ALM.dsd           # ALM 映射用 DSD 库
└── vtr9.0/                   # VTR 9.0 源码、架构 XML、flow 脚本
    └── vtr_flow/scripts/
        ├── run_vtr_flow.py
        ├── blif_pipe.py      # 非流水 BLIF -> 流水 BLIF 转换
        └── {FLAIC,ALM,FLAIC_com,ALM_com}.xml
```

所有路径在 `run_vtr_results.py` 与 `run_abc_results.py` 中均按脚本所在目录解析，不依赖当前工作目录。

## 2. 编译 VTR（在仓库内）

### 2.1 安装系统依赖

Ubuntu / Debian 下，在仓库的 `vtr9.0/` 目录执行：

```bash
cd <flaic-repo>/vtr9.0
./install_apt_packages.sh
pip install -r requirements.txt
```

脚本会安装 21 个系统包（`make`、`cmake`、`build-essential`、`pkg-config`、`bison`、`flex`、`python3-dev`、`python3-venv`、`libgtk-3-dev`、`libx11-dev`、`clang`、`libreadline-dev`、`gawk`、`tcl-dev`、`libffi-dev`、`git`、`graphviz`、`xdot`、`libboost-{system,python,filesystem}-dev`、`zlib1g-dev`）；Python 依赖为 `prettytable`、`lxml`、`psutil`、`pandas`、`numpy`、`scipy`、`click`、`black`、`pylint`、`orderedmultidict`。

建议额外安装 `libeigen3-dev`（解析布局求解器）与 `libtbb-dev`（并行执行引擎），二者不是硬性必需，但可启用完整功能与加速。第三方库（Cap'n Proto、pugixml、tatum、libblifparse、libsdcparse 等）均随 `vtr9.0/libs/EXTERNAL/` 内嵌提供，不需要 `git submodule update`，也不需要在系统里安装 capnproto。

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

`run_vtr_results.py` 只使用 `<flaic-repo>/vtr9.0/vtr_flow/scripts/run_vtr_flow.py` 与 `<flaic-repo>/vtr9.0/build/vpr/vpr`，架构 XML 也固定读取 `<flaic-repo>/vtr9.0/vtr_flow/scripts/`。若 `vpr` 尚未编译，脚本会在实际运行前明确报出 `missing built VPR binary` 并给出编译命令。因此**先在仓库内编译 VTR，再运行一键脚本**，整个复现在 `flaic-repo` 内闭环。

### 2.4 依赖自检、空间需求与编译排错

在编译前可一键检查依赖是否齐全（无输出即全部已装）：

```bash
for p in make cmake build-essential pkg-config bison flex python3-dev python3-venv \
         libgtk-3-dev libx11-dev clang libreadline-dev gawk tcl-dev libffi-dev git \
         graphviz xdot libboost-system-dev libboost-python-dev libboost-filesystem-dev \
         zlib1g-dev libeigen3-dev libtbb-dev; do
  dpkg -s "$p" >/dev/null 2>&1 || echo "MISSING: $p"
done
python3 -c 'import prettytable, lxml, psutil, pandas, numpy, scipy, click, black, pylint, orderedmultidict; print("python deps OK")'
```

**当前虚拟机（Ubuntu 22.04 / gcc 11.4 / cmake 3.22 / Python 3.10）核对结果**：上述 apt 包与 Python 包全部已安装；Eigen3 3.4、TBB 2021.5、ZLIB 1.2.11、GTK3 3.24、X11 1.7.5 均可被 CMake / pkg-config 找到；Cap'n Proto 使用内嵌源码；`ortools` 只在 `VPR_ENABLE_NOC_SAT_ROUTING=ON` 时需要（默认 OFF）。**依赖层面可以直接编译成功**，同版本源码已在该环境验证可构建出 `vpr`。

**空间需求（当前环境的实际限制）**：一次完整 `make` 的 `vtr9.0/build/` 约 **1.2 GB**，编译过程中还需额外临时空间；`abc/` 重新 `make` 的中间 `.o` 另需数百 MB。本机根分区当前仅剩约 **479 MB**（使用率 99%），因此目前**不要直接编译**，需先释放至少 2 GB 空间或挂载额外磁盘后再执行。

| 常见报错 | 处理方式 |
|---|---|
| `Could NOT find Eigen3` / Analytic Placement 被禁用 | `sudo apt install libeigen3-dev` 后重新配置编译 |
| ABC 报 `readline/readline.h: No such file` | `sudo apt install libreadline-dev`，或 `make ABC_USE_NO_READLINE=1` |
| ABC pthread 链接失败 | `make ABC_USE_NO_PTHREADS=1` |
| Cap'n Proto 相关头文件缺失 | 确认 `vtr9.0/libs/EXTERNAL/capnproto` 存在，或 `make CMAKE_PARAMS="-DVTR_ENABLE_CAPNPROTO=OFF"` |
| `ortools` 找不到 | 默认不需要；若手动开启 `VPR_ENABLE_NOC_SAT_ROUTING`，改回 OFF 或安装 OR-Tools |
| ABC 循环依赖检查失败 | 在 `abc/` 下 `find ./ -type f -exec touch "{}" \;` 后重新 `make` |
| 运行时报 `missing built VPR binary` | 先在 `vtr9.0/` 执行 `make -j$(nproc) vpr` |

## 3. 编译 ABC

仓库顶层 `abc/` 附带两个预计算的 DSD 映射库：`lib_all_big.dsd`（FLAIC）与 `lib_ALM.dsd`（ALM），用于 `dsd_load` + `if -k -K 8` 的映射流程。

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

`abc/abc` 二进制已在 `.gitignore` 中排除，不进版本库；源码与两个 `.dsd` 库均在仓库中。

**与一键复现的关系**：`run_vtr_results.py` 使用 `-start vpr` 跳过 ODIN/PARMYS/ABC 综合阶段，直接以现成 `.abc.blif` / `.abc_pipe.blif` 启动 VPR，因此**只跑 VPR 复现实验不需要编译 ABC**。若要按第 5 节从 Verilog 重新生成 `.parmys.blif` / `.abc.blif`，则需要 `abc/abc` 与编译后的 `vtr9.0/build/bin/yosys`。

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

## 5. 复现 ABC 阶段（Yosys/Parmys + ABC 映射）

`run_abc_results.py` 负责从 Verilog 源码出发，复现 `.parmys.blif`、ABC 映射与 `.abc_pipe.blif` 三个环节，共 47 × 2 = 94 个任务。每个 `<suite>_<arch>/<bench>/` 目录最终保留：`.parmys.blif`（Parmys 输入）、`abc0.out`（ABC 日志）、`<bench>.abc.blif`（非流水映射结果）、`<bench>.abc_pipe.blif`（供 VPR 使用的流水版）。

1. **Yosys/Parmys 阶段**：调用 VTR flow，只跑 parmys（`yosys` 前端）：
   ```bash
   run_vtr_flow.py <bench>.v <FLAIC.xml|ALM.xml> -start parmys -end parmys \
                   [-include benchmarks/verilog/koios/hard_block_include.v] \
                   -temp_dir <flaic-repo>/temp_abc/<suite>/<arch>/<bench>
   ```
   产出写入 `<suite>_<arch>/<bench>/<bench>.parmys.blif`。Koios 基准需要 `-include hard_block_include.v` 以启用 `complex_dsp` 与 `hard_mem` 宏（否则不会生成硬核 RAM/DSP 子模块）；VTR/MCNC 基准不需要。parmys 输出与架构无关，FLAIC/ALM 两份相同；已存在的 `.parmys.blif` 默认直接复用，加 `--force-parmys` 才重新生成。

2. **ABC 阶段**：VTR 的实际 ABC 环节在 `vtr9.0/vtr_flow/scripts/python_libs/vtr/abc/abc.py`，其中默认脚本为 `strash; ifraig -v; scorr -v; dc2 -v; dch -f; if -K 6 -v; mfs2 -v; write_hie ...`，`dsd_load` 一行原本是注释掉的。本脚本在内存中对该文件打补丁（**不修改仓库里被跟踪的 `abc.py`**），两套架构分别插入开头的 DSD 库并把映射命令改为 `if -k -K 8 -v`：

   | 架构 | 前置 DSD 库 | 映射命令 |
   | --- | --- | --- |
   | FLAIC | `dsd_load <flaic-repo>/abc/lib_all_big.dsd` | `if -k -K 8 -v` |
   | ALM   | `dsd_load <flaic-repo>/abc/lib_ALM.dsd` | `if -k -K 8 -v` |

   随后通过 VTR 的 `vtr.run(start=VtrStage.ABC, end=VtrStage.ABC)` 执行完整的时钟黑盒化/恢复流程（`blackbox_latches.pl`、`restore_multiclock_latch.pl`）。ABC 临时目录里只保留日志 `abc0.out` 与映射结果 `<bench>.abc.blif`，拷入 `<suite>_<arch>/<bench>/`，其余中间文件随 `temp_abc/` 一并清理。`vtr.paths` 原本指向 `<vtr9.0>/abc/abc`，脚本会自动重定向到仓库顶层的 `abc/abc` 与 `abc/abc.rc`。

   如需查看/手工使用补丁后的两份 `abc.py`，运行 `--dump-abc-scripts <DIR>`。

3. **流水化阶段（供 VPR 使用）**：紧接着调用 `vtr9.0/vtr_flow/scripts/blif_pipe.py --src <bench>.abc.blif --out <bench>.abc_pipe.blif`，在同一目录生成流水版 `<bench>.abc_pipe.blif`，与非流水版 `<bench>.abc.blif` 一一对应（与现有四个目录中的文件命名完全一致，可直接交给 `run_vtr_results.py` 跑 VPR）。

### 执行方式

```bash
cd <flaic-repo>
python3 run_abc_results.py                       # 全部 94 个任务
python3 run_abc_results.py --suite vtr           # 只跑 VTR 基准（已有 .parmys.blif）
python3 run_abc_results.py --benchmark spmv      # 只跑 spmv（两种架构）
python3 run_abc_results.py --skip-existing       # 跳过已有 .abc.blif + abc0.out + .abc_pipe.blif
python3 run_abc_results.py --check               # 依赖检查
python3 run_abc_results.py --dry-run             # 打印计划
python3 run_abc_results.py --self-test           # 校验两套补丁后的 ABC 命令串
python3 run_abc_results.py --dump-abc-scripts /tmp/abc_scripts
```

`--lut-k` 可改映射 LUT 数（默认 8），`--alm-k` 可单独覆盖 ALM 的 K 值。运行使用 `<flaic-repo>/temp_abc/` 作为临时目录，成功后自动清理，失败则保留现场。

### 依赖与验证结果

- 已有 `.parmys.blif` 的 22 个 VTR 基准可直接跑 ABC（只需 `abc/abc` 和两个 `.dsd`）；要从 Verilog 重新生成 `.parmys.blif`，还需编译 `vtr9.0/build/bin/yosys`（第 2 节）。
- `--check`：94 个任务的 Verilog 源码、include 头文件、XML、DSD、ABC 全部就位，仅缺尚未编译的 `yosys`。
- 真实单跑 `ch_intrinsics`（FLAIC，`lib_all_big.dsd` + `if -k -K 8 -v`）产出与仓库已有 `vtr_FLAIC/ch_intrinsics/ch_intrinsics.abc.blif` **逐行完全一致**（722 行）；ALM 版用 `lib_ALM.dsd` 映射出的 LUT 分布与现有文件接近但不逐行相同（DSD 库版本差异，可用 `--alm-k` 调整）。
- 生成 `.abc.blif` 后自动调用 `blif_pipe.py`，在同目录产出流水版 `.abc_pipe.blif`；`abc0.out` 为 ABC 原始日志。

## 6. 一键执行 VPR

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
- 已验证：`--dry-run` 生成 376 条计划且输入 0 缺失；未编译 `vtr9.0/build/vpr/vpr` 时脚本会报 `missing built VPR binary` 并提示编译命令。

## 7. 结果统计（ABC 的 nd/lev + VPR 的 CLB/Critical Path）

`collect_vtr_abc_stats.py` 递归搜索目录中的 `abc0.out` 与 `vpr*.out`，汇总成一个 Excel 工作簿（依赖 `openpyxl`：`pip3 install openpyxl`）：

```bash
cd <flaic-repo>
python3 collect_vtr_abc_stats.py \
    --root <结果根目录> --dirs vtr_FLAIC vtr_ALM \
    --out <结果根目录>/vtr_abc_vpr_stats.xlsx
```

- `--root` 默认 `~/vtr9.0/vtr_flow/scripts`；`--out` 默认同目录下的 `vtr_abc_vpr_stats.xlsx`；`--dirs` 可限定分组目录（如 `vtr_FLAIC vtr_ALM koios_FLAIC koios_ALM`），不传则扫描全部。
- 提取字段：`abc0.out` 取**最后一条**同时含 `nd =` 与 `lev =` 的 `print_stats` 行（ABC 最终映射网络统计）；`vpr*.out` 取 `Netlist clb blocks` 与**最后一条** `Critical path: ... ns`（VPR 多次 routing 迭代时最后一条即 `Final critical path delay (least slack)`）。
- 所有发现的 benchmark 都会列出；没有 `abc0.out` 时 `nd`/`lev` 留空，不跳过该行，也不影响 VPR 指标统计。
- 工作簿含三张表：`Results`（group、benchmark、nd、lev + 各 `vpr*.out` 配置的 `netlist_clb` / `critical_path_ns`）、`GeoMean`（按 group × 配置求 nd/lev/CLB/CP 的几何平均）、`Missing`（缺失的日志文件清单）。
- 已用 `vtr_FLAIC` / `vtr_ALM` 的 44 组结果验证（22 个基准 × 2 架构，4 种 VPR 配置，176 个 CLB/CP 数值与独立 CSV 统计完全一致）。
