# 大学PC引渡し｜第四部～第六部 Rev0.1

2026-12-13。対象は第三部が稼働済みの Ubuntu 24.04.5 Native。3つのZIPは、N02採用実行ソースと受領側の移植・検収手順をまとめたD班内の引渡し資産です。最初に ZIP_SHA256.txt を照合し、各ZIPを新規作業領域に展開して RELEASE_MANIFEST.sha256 を照合してください。

1. 配布パッケージ一覧と DEPENDENCY_INVENTORY.md で第三部・推論モデル・システム依存を確認する。
2. LINUX_NATIVE_PORTING_NOTES.md の L13〜L23案を施工条件として読み、各ZIPのREADMEの順に進める。
3. 第三部・原本Schema・採用ソースを保全し、必要なNative向け変更を別の作業コピーに記録する。出力は新規の検収領域に保存する。
4. ソース照合、オフライン検査、独立名前空間、実測の順で進める。該当する前提が欠ける場合はその段階をBLOCKEDとし、独立検査を続ける。

第三部の再構築は不要です。大学PCの既存Native構成については [固定報告](https://github.com/R-Mayumi/PhysicalAI_GroupD/tree/963777b5369a547a5655d727f671dd1d19583d01/docs/university_pc_reproduction) を参照してください。既存の判定は第四部PARTIAL（L07-G04 FAIL）、第五部SCAN_01静止参照実装、第六部PARTIAL_VALIDATED（A03総合FAIL）、第三部ENV-09 BLOCKEDです。各ZIPのN02検証と大学PCのNative移植完了は別工程です。OneDriveへの掲載担当はRoyです。
