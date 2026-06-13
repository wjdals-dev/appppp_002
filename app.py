import streamlit as st
import pandas as pd
import requests
import urllib.parse
import re
import matplotlib.pyplot as plt
import os
import matplotlib.font_manager as fm
from dotenv import load_dotenv  

# --- [🔥 1. 보안 설정: 로컬 .env 파일 자동 로드] ---
load_dotenv()

# --- [🔥 2. 한글 깨짐 통합 방어 설정] ---
if os.path.exists('/usr/share/fonts/truetype/nanum/NanumGothic.ttf'):
    fe = fm.FontEntry(fname=r'/usr/share/fonts/truetype/nanum/NanumGothic.ttf', name='NanumGothic')
    fm.fontManager.ttflist.insert(0, fe)
    plt.rcParams['font.family'] = 'NanumGothic'
else:
    plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

# --- [🔥 3. 삼중 보안 API 키 획득 매트릭스] ---
ENV_ID = os.environ.get("NAVER_CLIENT_ID", "")
ENV_SECRET = os.environ.get("NAVER_CLIENT_SECRET", "")

try:
    if "NAVER_CLIENT_ID" in st.secrets and "NAVER_CLIENT_SECRET" in st.secrets:
        ENV_ID = st.secrets["NAVER_CLIENT_ID"]
        ENV_SECRET = st.secrets["NAVER_CLIENT_SECRET"]
except Exception:
    pass

# --- [웹 대시보드 메인 설정] ---
st.set_page_config(page_title="팀 경영 - 리뷰 진실성 판별기", layout="wide")
st.title("🍔 배달 앱 메뉴별 리뷰 진실성 판별기")
st.caption("11조 팀 경영 (정기쁨, 표정민) | 기말 프로젝트")

# 사이드바 설정
st.sidebar.header("🔍 설정 및 입력")

if not ENV_ID or not ENV_SECRET:
    st.sidebar.subheader("🔑 네이버 API 키 입력")
    final_id = st.sidebar.text_input("네이버 Client ID 입력", value="", type="password")
    final_secret = st.sidebar.text_input("네이버 Client Secret 입력", value="", type="password")
else:
    final_id = ENV_ID
    final_secret = ENV_SECRET
    st.sidebar.success("🔒 API 키가 환경변수를 통해 안전하게 자동 연동되었습니다.")

search_keyword = st.sidebar.text_input("분석할 음식점/메뉴 키워드 입력", value="부산 서면 맛집")
display_count = st.sidebar.slider("분석할 데이터 개수 지정", 10, 50, 38)
start_button = st.sidebar.button("🚀 공식 API 데이터 분석 시작")

# --- [네이버 공식 검색 API 함수] ---
def get_naver_api_data(query, display, client_id, client_secret):
    if not client_id or not client_secret:
        st.error("🚨 API 키를 찾을 수 없습니다. .env 파일을 확인하거나 사이드바에 입력해 주세요!")
        return get_backup_dataframe()

    encText = urllib.parse.quote(query)
    url = f"https://openapi.naver.com/v1/search/blog?query={encText}&display={display}"
    
    headers = {
        "X-Naver-Client-Id": client_id,
        "X-Naver-Client-Secret": client_secret
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=5)
        if response.status_code == 200:
            items = response.json().get('items', [])
            review_list = []

            for item in items:
                clean_title = re.sub(r'<[^>]+>', '', item.get('title', ''))
                clean_description = re.sub(r'<[^>]+>', '', item.get('description', ''))
                full_text = f"{clean_title} {clean_description}"
                
                review_list.append({"Review": full_text.strip()})
            
            if review_list:
                return pd.DataFrame(review_list)
        else:
            st.error(f"네이버 API 호출 실패 (에러코드: {response.status_code})")
    except Exception as e:
        st.error(f"연결 에러 발생: {e}")
        
    return get_backup_dataframe()

def get_backup_dataframe():
    st.warning("⚠️ 실시간 데이터 연동 실패로 백업 데이터셋을 표시합니다.")
    backup_data = [
        {"Review": "여기 진짜 인생 맛집입니다!! 메뉴들 다 너무 맛있고 직원분들도 엄청 친절하셔서 자주 와요 대박 추천!!"},
        {"Review": "리뷰 이벤트 참여로 작성합니다~ 양도 푸짐하고 깔끔하니 아주 좋습니다 최고최고!! 소정의 서비스를 받았지만 솔직해요"},
        {"Review": "그냥 저냥 먹을만 한데 웨이팅 길게 해서 먹을 정도는 절대 아닌듯.. 평범한 식당입니다."},
        {"Review": "전반적으로 깔끔하고 맛있어용!! 가격이 조금 비싸긴 하지만 아쉽진 않아요 ㅎㅎ"},
        {"Review": "인스타에서 존맛 대박 맛집이라고 해서 기대했는데 완전 실망... 다신 안 와요 너무 비싸고 냄새나요"},
        {"Review": "음식에서 머리카락 나오고 불친절의 끝판왕이네요... 기분 다 잡쳤습니다 별로예요"}
    ]
    return pd.DataFrame(backup_data)

# --- [🔍 판별 알고리즘: 황금 비율 연동형 탐지 모델] ---
def analyze_reviews(df):
    strong_pos = ['인생', '역대급', '존맛', '최고', '강추', '대박', '완벽', '존맛탱', '맛집', '추천']
    normal_pos = ['좋은', '맛있', '친절', '푸짐', '깔끔', '만족', '괜찮', '좋았', '방문', 'ㅎㅎ', 'ㅋㅋ']
    neg_words = ['실망', '최악', '별로', '냄새', '불친절', '아쉽', '잡쳤', '다신 안', '그저 그런', '평범', '비싸']
    ad_keywords = ['제공받아', '협찬', '지원받아', '체험단', '원고료', '서비스를', '소정의', '이벤트', '포스팅']
    
    sentiment_scores = []
    suspicion_scores = []
    
    for idx, row in df.iterrows():
        review = row['Review']
        
        s_pos_ct = sum(1 for w in strong_pos if w in review)
        n_pos_ct = sum(1 for w in normal_pos if w in review)
        neg_ct = sum(1 for w in neg_words if w in review)
        ad_ct = sum(1 for w in ad_keywords if w in review)
        exclamation_ct = review.count('!') + review.count('~')
        
        # 감성 점수 매핑 계산
        score = 55 + (s_pos_ct * 12) + (n_pos_ct * 6) - (neg_ct * 20)
        score += min(10, len(review) // 15)
        sentiment_score = max(15, min(100, score))
        sentiment_scores.append(sentiment_score)
        
        # 의심 점수 기본 설계 (텍스트 특징점 추출 가중치 강화)
        susp_score = (ad_ct * 35) + (s_pos_ct * 8) + (exclamation_ct * 4) - (neg_ct * 10)
        if len(review) < 65: 
            susp_score += 15
        suspicion_scores.append(susp_score)
        
    df['Sentiment_Score'] = sentiment_scores
    df['Suspicion_Score'] = suspicion_scores
    
    # 🌟 [핵심 변경] 감성 점수 기반 별점 분배 (네이버 블로그의 '무조건 긍정' 특성을 반영해 5점 허들 상향)
    ratings = []
    for idx, row in df.iterrows():
        s = row['Sentiment_Score']
        if s >= 85: ratings.append(5.0)
        elif s >= 70: ratings.append(4.0)
        elif s >= 55: ratings.append(3.0)
        elif s >= 40: ratings.append(2.0)
        else: ratings.append(1.0)
    df['Rating'] = ratings
    df['Star_Score'] = df['Rating'] * 20
    
    # 하이브리드 자동 보정 임계치 적용
    mean_susp = df['Suspicion_Score'].mean()
    std_susp = df['Suspicion_Score'].std() if df['Suspicion_Score'].std() != 0 else 1.0
    
    trust_statuses = []
    for idx, row in df.iterrows():
        susp = row['Suspicion_Score']
        
        # 집단 평균값 기준 편차 분석형 조건문
        if susp >= (mean_susp + 0.4 * std_susp):
            trust_statuses.append("📢 광고 의심")
        elif susp >= (mean_susp - 0.5 * std_susp):
            trust_statuses.append("⚠️ 신뢰도 주의")
        else:
            trust_statuses.append("✅ 정상 리뷰")
            
    df['Trust_Status'] = trust_statuses
    return df

# --- [메인 대시보드 로직] ---
if start_button:
    with st.spinner("🔐 가중치 매트릭스 기반 텍스트 자연어 처리 분석 중..."):
        df = get_naver_api_data(search_keyword, display_count, final_id, final_secret)
        
    if not df.empty:
        df = analyze_reviews(df)
        st.success(f"🎉 데이터 분석 완료! 총 {len(df)}개의 표본을 성공적으로 처리했습니다.")
        
        # 🌟 [핵심 변경] 3분할 레이아웃 적용
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.subheader("📊 1. 신뢰도 대시보드")
            fig, ax = plt.subplots(figsize=(6, 4))
            
            def get_color(status):
                if '광고' in status: return '#f39c12' # 주황
                if '주의' in status: return '#e74c3c' # 빨강
                return '#2ecc71' # 초록
                
            colors_scatter = df['Trust_Status'].apply(get_color)
            
            # 가로축 정렬 상태에서 시각적 시인성을 높이는 지터링 기술 적용
            deterministic_jitter = (df.index % 5 - 2) * 1.5
            jittered_x = df['Star_Score'] + deterministic_jitter
            
            ax.scatter(jittered_x, df['Sentiment_Score'], c=colors_scatter, alpha=0.75, edgecolors='black', s=130)
            ax.set_title('실제 평점 vs AI 감성 스코어', fontsize=11, fontweight='bold')
            ax.set_xlabel('데이터 평점 점수 (100점 환산)', fontsize=9)
            ax.set_ylabel('AI 텍스트 감성 점수', fontsize=9)
            ax.set_xlim(10, 110)
            ax.set_ylim(10, 110)
            ax.grid(True, linestyle='--', alpha=0.5)
            st.pyplot(fig)
            
        with col2:
            st.subheader("🚨 2. 진실성 경보 비율")
            fig2, ax2 = plt.subplots(figsize=(6, 4))
            
            status_counts = df['Trust_Status'].value_counts().reindex(["✅ 정상 리뷰", "⚠️ 신뢰도 주의", "📢 광고 의심"], fill_value=0)
            
            color_map = {"✅ 정상 리뷰": "#2ecc71", "⚠️ 신뢰도 주의": "#e74c3c", "📢 광고 의심": "#f39c12"}
            colors_pie = [color_map[idx] for idx in status_counts.index]
            
            status_counts.plot(kind='pie', autopct='%1.1f%%', colors=colors_pie, ax=ax2, startangle=90, wedgeprops={'edgecolor': 'black'}, fontsize=10)
            ax2.set_ylabel('')
            ax2.set_title('의심 리뷰 비율 현황', fontsize=11, fontweight='bold')
            st.pyplot(fig2)

        with col3:
            st.subheader("⭐ 3. AI 환산 별점 분포")
            fig3, ax3 = plt.subplots(figsize=(6, 4))
            
            # 1점부터 5점까지 고정
            rating_counts = df['Rating'].value_counts().reindex([1.0, 2.0, 3.0, 4.0, 5.0], fill_value=0)
            
            bars = ax3.bar([f"{int(x)}점" for x in rating_counts.index], rating_counts.values, color='#3498db', edgecolor='black')
            ax3.set_title('메뉴별 리뷰 별점 분포', fontsize=11, fontweight='bold')
            ax3.set_ylabel('리뷰 수 (개)', fontsize=9)
            ax3.grid(axis='y', linestyle='--', alpha=0.5)
            
            # 막대 위에 개수 텍스트 표시
            for bar in bars:
                height = bar.get_height()
                ax3.text(bar.get_x() + bar.get_width()/2., height, f'{int(height)}', ha='center', va='bottom', fontsize=10)
                
            st.pyplot(fig3)
            
        st.markdown("---")
        st.subheader("📋 4. 수집 데이터 및 상세 진실성 판별 리스트 보고")
        st.dataframe(df[['Rating', 'Trust_Status', 'Review']], use_container_width=True)