# ------------------------------------------------------------
# AI 채팅 웹앱 (Solar API 사용)
# 업스테이지(Upstage)의 Solar API(solar-open2 모델)를 이용해서
# 실시간으로 글자가 흘러나오는 채팅 앱을 만듭니다.
# ------------------------------------------------------------

import streamlit as st       # 웹 화면(UI)을 만드는 라이브러리예요
from openai import OpenAI    # Solar API가 OpenAI와 호환되는 방식이라, openai 라이브러리를 그대로 사용해요

# 브라우저 탭 제목/아이콘을 설정해요
st.set_page_config(page_title="AI 데이터 분석 선생님", page_icon="🧑‍🏫")

st.title("🧑‍🏫 AI 데이터 분석 선생님")
st.caption("데이터 분석이 궁금할 때 편하게 물어보세요. 따뜻하고 친절하게 한국어로 답해드려요.")

# ------------------------------------------------------------
# AI의 성격(시스템 프롬프트)을 정해줘요.
# 이 문장은 대화창에는 보이지 않지만, AI가 답할 때 항상 참고하는 "역할 설명서"예요.
# ------------------------------------------------------------
SYSTEM_PROMPT = "너는 따뜻하고 친절한 데이터 분석 선생님이야. 반드시 순수 한국어로만 답해"

# ------------------------------------------------------------
# secrets(비밀 금고)에서 API 키를 불러와서 OpenAI 클라이언트를 만들어요.
# base_url을 Solar API 주소로 바꿔주면, openai 라이브러리로 Solar API를 그대로 쓸 수 있어요.
# 스트림릿 클라우드의 [App] > [Settings] > [Secrets] 에
# SOLAR_API_KEY = "여기에_키_입력" 형태로 등록되어 있어야 해요.
# ------------------------------------------------------------
try:
    client = OpenAI(
        api_key=st.secrets["SOLAR_API_KEY"],
        base_url="https://api.upstage.ai/v1",
    )
except (KeyError, FileNotFoundError):
    st.error("🔑 API 키를 찾을 수 없어요. secrets에 SOLAR_API_KEY가 등록되어 있는지 확인해 주세요.")
    st.stop()  # 키가 없으면 여기서 앱 실행을 멈춰요

# ------------------------------------------------------------
# 대화 기록을 세션 상태(session_state)에 저장해요.
# 세션 상태는 페이지를 새로고침하기 전까지 값이 계속 유지되는 "메모장" 같은 공간이에요.
# 이 메모장 덕분에 AI가 이전 대화 내용을 기억하며 이어서 답할 수 있어요.
# ------------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []  # 예: [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]

# ------------------------------------------------------------
# 지금까지 나눈 대화를 화면에 말풍선(채팅 버블) 형태로 그려줘요.
# ------------------------------------------------------------
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


def ask_solar(chat_history):
    """
    Solar API에 대화 기록을 보내고, 답변을 스트리밍(실시간)으로 받아오는 함수예요.
    이 함수는 답을 한 번에 돌려주지 않고, yield로 글자 조각을 하나씩 계속 내보내요.
    그러면 st.write_stream이 그 조각들을 실시간으로 화면에 이어 붙여서 보여줘요.
    """
    # 맨 앞에 시스템 프롬프트를 넣고, 그 뒤에 지금까지의 대화를 이어 붙여요
    api_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + chat_history

    stream = client.chat.completions.create(
        model="solar-pro3",         # Upstage 콘솔에서 확인한 실제 사용 가능한 모델명이에요
        messages=api_messages,
        stream=True,               # 답을 한 번에 받지 않고 조각조각(스트리밍) 받아요
        reasoning_effort="minimal",   # 추론(생각) 기능을 꺼서 답이 더 빨리 나오게 해요
    )

    for chunk in stream:
        # 일부 응답 조각(chunk)은 choices가 비어있을 수 있어요 (예: 스트림 맨 끝 조각).
        # 비어있으면 건너뛰어서, "리스트 인덱스 범위 초과" 같은 오류를 방지해요.
        if not chunk.choices:
            continue

        # 조각(chunk) 안에 실제로 나온 글자가 있으면 그 글자만 꺼내서 내보내요
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta


# ------------------------------------------------------------
# 채팅 입력창: 사용자가 메시지를 입력하고 엔터를 치면 아래 코드가 실행돼요.
# ------------------------------------------------------------
user_input = st.chat_input("데이터 분석에 대해 무엇이든 물어보세요!")

if user_input:
    # 1) 사용자가 보낸 메시지를 대화 기록에 추가하고, 화면에도 바로 보여줘요
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # 2) AI의 답변을 말풍선 안에서 스트리밍(실시간)으로 보여줘요
    with st.chat_message("assistant"):
        try:
            # st.write_stream은 ask_solar가 내보내는 글자 조각들을
            # 실시간으로 이어 붙여서 화면에 보여주고, 완성된 전체 답을 돌려줘요
            full_response = st.write_stream(ask_solar(st.session_state.messages))
        except Exception as error:
            # API 요청이 실패하면(키 오류, 네트워크 오류, 서버 오류 등)
            # 오류 화면을 그대로 보여주지 않고, 친절한 한국어 안내만 보여줘요
            full_response = "😥 지금은 답변을 가져오지 못했어요. 잠시 후 다시 시도해 주세요."
            st.error(full_response)

            # ↓↓↓ 원인 파악용 임시 코드예요. 문제를 다 고친 뒤에는 지워도 돼요. ↓↓↓
            with st.expander("🔍 자세한 오류 내용 보기 (디버깅용)"):
                st.code(str(error))

    # 3) AI의 답변도 대화 기록에 저장해서, 다음 질문에 이어서 답할 수 있게 해요
    st.session_state.messages.append({"role": "assistant", "content": full_response})
