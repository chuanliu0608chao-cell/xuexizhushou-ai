# 可用的 art8 语音固件备份

备份日期：2026-12-29（北京时间）。

这是用户确认当前语音对话效果很好的 **art8** 固件。它基于 [passport-os](https://github.com/manchunx7-bit/passport-os) **0.2.0-rc.78**（上游提交 `dbbb45f`），修改为开机直接进入小智对话：已保存 Wi-Fi 时直接进入小智，未保存 Wi-Fi 时仍进入原来的手机配网。此前单独开发的学习伴侣界面、学科菜单不在这版固件中。

## 文件和校验值

芯片为 ESP32-C3，Flash 大小 8MB。

| 文件 | 烧录地址 | 大小（字节） | SHA-256 |
| --- | --- | ---: | --- |
| firmware/passport-os-art8.bin | 0x10000 | 3911792 | 84a7e59058c65f8fd91efdb554fa3754da655000e34c8d7717c11cceebdfa4d6 |
| firmware/passport-os-art8.elf | 不烧录，用于调试 | 30711584 | b14b7829f9fc8e9e5434bf46a162a68dd09758bfdca2a0060f473537a6501c8f |
| firmware/bootloader.bin | 0x0 | 21136 | 1d4378f704e514376cae7ac3ded19df4e17e84f482982fccf879e51924d52fbb |
| firmware/partition-table.bin | 0x8000 | 3072 | 5cc116533e5b5a01a365b207766b9ae360b5137563d997f0677f71ebb1fe5cca |

本备份由编译产物组成，不是从设备闪存读出的整片镜像。应用镜像不能从 0x0 烧录。

## 恢复方式

烧录前先获得用户确认，并校验文件：在本目录运行 `sha256sum -c SHA256SUMS`；Windows PowerShell 可用 `Get-FileHash -Algorithm SHA256 <文件>` 对照。

设备上已有相同的 passport-os 引导程序和分区表时，只需把 `firmware/passport-os-art8.bin` 写入 **0x10000**，即可保留 Wi-Fi 和其他设置：

```bash
cd firmware
python -m esptool --chip esp32c3 -p COM3 write_flash --flash_mode dio --flash_freq 80m --flash_size 8MB 0x10000 passport-os-art8.bin
```

不要执行整片擦除，也不要写入 NVS 分区（0x9000）。引导程序和分区表仅在确实需要时分别写入上表地址。

## 源码

- `source/`：与 art8 对应的完整项目源码，共 819 个文件，已与 Ubuntu 构建目录逐文件核对内容一致。保留原项目许可证 `source/LICENSE`。
- `patches/changes-from-upstream.diff`：相对于 passport-os `dbbb45f` 的全部改动，仅涉及 `main/main.cc`。
- `patches/changes-from-previous.diff`：相对于上一版 art7 的改动。
- `manifest.json`：版本、来源和固件信息。
- `SHA256SUMS`：本备份内除它自身以外所有文件的 SHA-256。

重新编译进入 `source/`，使用 ESP-IDF 5.5.3：

```bash
PASSPORT_LOCALE=zh-CN bash build.sh
```

编译需要联网下载 `source/dependencies.lock` 中锁定的依赖；这些依赖未放入备份。

## 未包含的内容

未包含 Git 历史、设备上的 NVS 数据、Wi-Fi 凭据、令牌、`sdkconfig.local`、串口日志、编译缓存和下载的第三方依赖。已对复制内容进行常见密钥扫描，未发现实际的个人凭据。
