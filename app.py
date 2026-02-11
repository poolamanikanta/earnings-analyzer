from textblob import TextBlob
import matplotlib.pyplot as plt
import json
import streamlit as st
import pdfplumber
import os
from dotenv import load_dotenv
from openai import OpenAI
from prompts import SYSTEM_PROMPT
from collections import Counter
import re
from fpdf import FPDF

# Load API key
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# -----------------------------
# Functions
# -----------------------------
def extract_text_from_pdf(file):
    text = ""
    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            text += page.extract_text()
    return text

def analyze_transcript(transcript_text):
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": transcript_text}
        ]
    )
    content = response.choices[0].message.content
    return json.loads(content)

def get_sentiment_score(text):
    blob = TextBlob(text)
    return round(blob.sentiment.polarity, 2)  # -1 (negative) to +1 (positive)

RISK_WORDS = ["risk", "uncertainty", "decline", "loss", "volatility", "margin pressure"]

def risk_word_count(text):
    text_lower = text.lower()
    counts = Counter()
    for word in RISK_WORDS:
        counts[word] = len(re.findall(r'\b' + word + r'\b', text_lower))
    return counts

def generate_pdf(result, sentiment_score):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "Earnings Call Analysis", ln=True, align="C")

    pdf.set_font("Arial", '', 12)
    pdf.ln(10)
    pdf.cell(0, 10, f"Revenue Summary: {result['revenue_summary']}", ln=True)
    pdf.cell(0, 10, f"Guidance Changes: {result['guidance_changes']}", ln=True)
    pdf.cell(0, 10, f"Key Risks: {result['key_risks']}", ln=True)
    pdf.cell(0, 10, f"Strategic Priorities: {result['strategic_priorities']}", ln=True)
    pdf.cell(0, 10, f"Sentiment: {result['sentiment']} ({sentiment_score})", ln=True)
    pdf.ln(5)
    pdf.multi_cell(0, 10, f"Executive Summary: {result['executive_summary']}")

    pdf_file = "Earnings_Call_Analysis.pdf"
    pdf.output(pdf_file)
    return pdf_file

# -----------------------------
# Streamlit UI
# -----------------------------
st.title("AI Earnings Call Analyzer")

uploaded_file = st.file_uploader("Upload Earnings Call Transcript (PDF)", type="pdf")

if uploaded_file:
    with st.spinner("Analyzing transcript..."):
        # Extract text
        text = extract_text_from_pdf(uploaded_file)

        # Analyze transcript with LLM
        result = analyze_transcript(text)

        # Sentiment score
        sentiment_score = get_sentiment_score(text)

        # Display structured results
        st.subheader("Revenue Summary")
        st.write(result["revenue_summary"])

        st.subheader("Guidance Changes")
        st.write(result["guidance_changes"])

        st.subheader("Key Risks")
        st.write(result["key_risks"])

        st.subheader("Strategic Priorities")
        st.write(result["strategic_priorities"])

        st.subheader("Sentiment")
        st.write(f"{result['sentiment']} ({sentiment_score})")

        st.subheader("Executive Summary")
        st.write(result["executive_summary"])

        # Risk word frequency chart
        counts = risk_word_count(text)
        if sum(counts.values()) > 0:
            st.subheader("Risk Word Frequency")
            fig, ax = plt.subplots()
            ax.bar(counts.keys(), counts.values(), color='red')
            st.pyplot(fig)
        else:
            st.write("No risk words found in transcript.")

        # PDF download button
        if st.button("Download PDF Report"):
            pdf_file = generate_pdf(result, sentiment_score)
            with open(pdf_file, "rb") as f:
                st.download_button("Click to Download PDF", f, file_name=pdf_file)
