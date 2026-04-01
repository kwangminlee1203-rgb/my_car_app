import streamlit as st
import pandas as pd

# 1. 앱 페이지 설정
st.set_page_config(page_title="차량 인도 통합 관리", layout="wide")

# 2. 공통 정보 및 설정
SHEET_ID = "1aE9g88hilxG5wY5kgRlGLNzr5hXZFLASnouYaDlPbew"
SHOW_COLUMNS = ["매출일자", "고객명", "담당PRO", "차량", "담당SC", "보증", "소모품", "가입일"]

# 3. 사이드바 메뉴
st.sidebar.title("📌 메뉴 설정")
selected_sheet = st.sidebar.radio(
    "보고 싶은 현황을 선택하세요",
    ["출고&시승", "출고명단", "보증&소모품", "데모카"]
)

sheet_map = {
    "출고&시승": "707499292",
    "출고명단": "790645300",
    "보증&소모품": "342335133",
    "데모카": "0"
}

# 4. 메인 화면 타이틀
st.title(f"🏎️ {selected_sheet}")
st.markdown("---")

# 5. 데이터 가져오기 및 처리 로직
gid = sheet_map[selected_sheet]
csv_url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={gid}"

try:
    # 데이터 불러오기
    df = pd.read_csv(csv_url, encoding='utf-8')

    # --- [경우 1] 출고&시승 시트 (707) ---
    if gid == "707499292":
        try:
            df_raw = df.copy()
            sections = [
                {"title": "🚗 전시장 출고", "key": "전시장 출고"},
                {"title": "💼 외부 및 연장", "key": "외부 및 연장"},
                {"title": "🏎️ 시승 현황", "key": "시승"}
            ]
            for sec in sections:
                st.subheader(sec['title'])
                start_pos = -1
                for idx, row in df_raw.iterrows():
                    if sec['key'] in str(row.values):
                        start_pos = idx
                        break
                
                if start_pos != -1:
                    sec_slice = df_raw.iloc[start_pos : start_pos + 12]
                    header_idx = -1
                    for s_idx, s_row in sec_slice.iterrows():
                        if 'RRO' in str(s_row.values):
                            header_idx = s_idx
                            break
                    
                    if header_idx != -1:
                        table_data = df_raw.iloc[header_idx : header_idx + 8].copy()
                        html = "<table style='width:100%; border-collapse:collapse; margin-bottom:20px; border-top:2px solid #555;'>"
                        cols = table_data.iloc[0]
                        target_indices = [i for i, c in enumerate(cols) if str(c) in ["RRO", "All Total", "26' Total"]]
                        
                        # 헤더
                        html += "<tr style='border-bottom:1px solid #555;'>"
                        for i in target_indices:
                            html += f"<th style='padding:10px; text-align:center;'>{cols.iloc[i]}</th>"
                        html += "</tr>"
                        
                        # 데이터 행
                        for _, row in table_data.iloc[1:].iterrows():
                            name_val = str(row.iloc[target_indices[0]]).strip()
                            # 0이나 빈 값 건너뛰기
                            if name_val in ['0', '0.0', 'nan', 'None', '']: continue
                            
                            is_total = "Total" in name_val
                            row_style = "font-weight:bold; border-top:1px solid #555;" if is_total else ""
                            html += f"<tr style='border-bottom:1px solid #222; {row_style}'>"
                            for i in target_indices:
                                val = str(row.iloc[i]).replace(".0", "") if str(row.iloc[i]) != 'nan' else ""
                                html += f"<td style='padding:8px; text-align:center;'>{val}</td>"
                            html += "</tr>"
                        html += "</table>"
                        st.markdown(html, unsafe_allow_html=True)
        except Exception as e:
            st.error(f"요약 표 생성 에러: {e}")

    # --- [경우 2] 그 외 리스트 (출고명단, 보증&소모품, 데모카) ---
    else:
        if gid == "0":  # 데모카 특화
            available_cols = ["비고", "차량", "VIN", "차량번호", "등록일"]
            display_df = df[available_cols].copy()
            display_df = display_df[display_df['비고'].str.contains('데모|전시', na=False)]
        else:
            available_cols = [col for col in SHOW_COLUMNS if col in df.columns]
            display_df = df[available_cols].copy()

        # [초강력 세척] None, nan, .0 소수점 제거
        display_df = display_df.fillna("")
        for col in display_df.columns:
            display_df[col] = display_df[col].astype(str).str.replace(r'\.0$', '', regex=True)
            # 글자 형태의 None/nan/null을 진짜 빈 칸으로 변환
            display_df[col] = display_df[col].apply(lambda x: "" if str(x).lower() in ['none', 'nan', 'null'] else x)
            display_df[col] = display_df[col].str.strip()

        # [유령 행 제거] 두 번째 열(차종/고객명)이 비어있으면 삭제
        display_df = display_df[display_df.iloc[:, 1] != ""]

        # 상단 수치 표시
        if gid == "0":
            d_cnt = len(display_df[display_df['비고'].str.contains('데모', na=False)])
            e_cnt = len(display_df[display_df['비고'].str.contains('전시', na=False)])
            c1, c2, c3 = st.columns([1, 1, 4])
            c1.metric("🏎️ 데모차량", f"{d_cnt}대")
            c2.metric("🏛️ 전시차량", f"{e_cnt}대")
        else:
            st.metric(f"📊 {selected_sheet} 건수", f"{len(display_df)}건")

        # 인덱스 없이 데이터 출력 (높이 설정 제거로 빈 공간 방지)
        st.dataframe(display_df, use_container_width=True, hide_index=True)

# ⚠️ 짝꿍 블록 (에러 처리)
except Exception as e:
    st.error(f"데이터를 불러오는 중 오류가 발생했습니다: {e}")
    st.info("구글 시트 공유 설정을 확인해 주세요.")

# 6. 새로고침 버튼 (항상 맨 아래)
st.sidebar.markdown("---")
if st.sidebar.button("🔄 데이터 새로고침"):
    st.cache_data.clear()
    st.rerun()