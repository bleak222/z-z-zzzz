import streamlit as st
import dashscope
from dashscope import MultiModalConversation
import pandas as pd
import io
import re

# 配置你的 API Key
dashscope.api_key = "sk-ee8796259498463d99f35b45cf017c9c"

st.set_page_config(page_title="工業儀表自動化提取", layout="centered")

st.markdown("""
    <style>
    .main {
        background-color: #f5f7f9;
    }
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
        background-color: #007bff;
        color: white;
    }
    </style>
    """, unsafe_allow_html=True)

st.title("🏭 繼電器測試儀數據提取系統")
st.info("請上傳測試儀屏幕照片，系統將自動識別並轉換為 Excel 表格。")

uploaded_file = st.file_uploader("選擇儀表照片 (JPG/PNG)", type=["jpg", "png", "jpeg"])

if uploaded_file:
    # 顯示上傳的圖片
    st.image(uploaded_file, caption="待處理照片", use_column_width=True)
    
    if st.button("🔍 開始智能識別"):
        with st.spinner("正在分析屏幕數據，請稍候..."):
            # 保存臨時文件
            temp_path = "temp_img.jpg"
            with open(temp_path, "wb") as f:
                f.write(uploaded_file.getbuffer())

            # 調用 Qwen-VL-Max
            messages = [{
                'role': 'user',
                'content': [
                    {'image': f'file://{temp_path}'},
                    {'text': '你是一個專業的工業數據記錄員。請提取圖中藍色屏幕內的所有測試參數。要求：輸出為標準的 CSV 格式，包含"項目"和"數值"兩列。必須包含：線圈電阻(及轉換值)、接觸阻抗(NO/NC)、吸合電壓、釋放電壓、時間參數等。不要輸出任何多餘文字。'}
                ]
            }]
            
            response = MultiModalConversation.call(model='qwen-vl-max', messages=messages)

            if response.status_code == 200:
                res_text = response.output.choices[0].message.content[0]['text']
                
                # 簡單清理 Markdown 標籤
                csv_data = re.sub(r'```csv\n|```', '', res_text).strip()
                
                try:
                    df = pd.read_csv(io.StringIO(csv_data))
                    st.success("✅ 識別完成")
                    
                    # 數據展示
                    st.subheader("數據預覽")
                    st.dataframe(df, use_container_width=True)
                    
                    # 轉換為 Excel 下載
                    output = io.BytesIO()
                    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                        df.to_excel(writer, index=False, sheet_name='測試結果')
                    
                    st.download_button(
                        label="📥 下載 Excel 報表",
                        data=output.getvalue(),
                        file_name="繼電器測試數據.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
                except Exception as e:
                    st.error("表格解析出錯，識別到的原始文本如下：")
                    st.text(res_text)
            else:
                st.error(f"API 調用失敗：{response.message}")