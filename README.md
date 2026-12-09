# Green Loop · 香港社区回收

Green Loop 是 CUHK Data Hack 2026 的参赛项目。团队用香港住宅样本和回收点位置识别服务缺口，比较流动回收与新站选址，并用居民端原型演示回收登记和奖励兑换。1,231 个住宅样本中，151 个符合项目的欠服务定义。[项目复盘与改进优先级](docs/project_review.md)

## 查看比赛数据

GitHub 上可以直接查看逐样本的服务距离、半径内点数、住房类别和欠服务标记。情境表给出各方案的成本假设及覆盖变化。[覆盖数据](research/results/coverage_sample.csv) · [成本与效果情境](research/results/scenarios.csv) · [团队记录的数据来源](research/source_citation.md)

## 运行 Android 居民端

需要支持 Dart 3.11.4 的 Flutter SDK、Android SDK，以及模拟器或已连接的 Android 设备。在仓库根目录运行：

```sh
flutter pub get
flutter run
```

打开 Forest，选择一棵成熟树，收获一枚代币，再进入 Rewards 查看余额和流水。Recycle 支持按重量或件数估算，提交后显示待核实。Android 原型使用会话内演示账号，重启会恢复样例状态。比赛工作区另有支持 SQLite 和多角色审核的 Streamlit 居民端。

## 重算空间分析与打包看板

这两项命令使用团队原有的 `HACKATHON` 数据目录。重算需要其 `clean_data/`，打包还需要 `analysis/step4`、`step4b`、`step5` 的结果及两张 WebP 配图。在下面的命令中用实际目录替换 `PATH_TO_HACKATHON`。`audit-step4` 可用于和原结果比较。

```sh
python -m pip install "geopandas>=1.0" "shapely>=2.0" pandas numpy matplotlib tabulate
python research/analysis/step4/step4_diagnosis.py --project-dir "PATH_TO_HACKATHON" --output-dir audit-step4
python research/analysis/step5/step5_quant_model.py --step4-dir audit-step4 --output-dir audit-step5
python research/build_dist.py --project-dir "PATH_TO_HACKATHON" --output-dir dashboard
python -m pip install -r dashboard/requirements.txt
python -m streamlit run dashboard/app_tc.py
```

重算输出写入 `audit-step4` 和 `audit-step5`。打包命令读取指定比赛目录下已采用的分析表。英文看板入口为 `dashboard/app.py`，繁体中文入口为 `dashboard/app_tc.py`。分发目录也提供 macOS/Linux 启动脚本 `run.sh`。
