# 商品匹配人工确认工具

一个基于 Streamlit 构建的商品匹配结果人工审核工具，支持 Excel 导入、状态标记、图片预览与结果导出。

## 功能

- 上传匹配结果 Excel 文件（含 A/B 店铺字段）
- 按状态筛选（未处理 / 匹配成功 / 匹配失败）
- 图片预览（支持带图链接的列）
- 实时保存操作状态（JSON 持久化）
- 导出“匹配成功”与“原始数据”到 Excel

## 运行方式

```bash
pip install -r requirements.txt
streamlit run app.py