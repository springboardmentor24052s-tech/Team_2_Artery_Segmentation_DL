
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

ROOT = Path(__file__).resolve().parent

st.set_page_config(
    page_title="Artery Stenosis Analysis",
    page_icon="ðŸ«€",
    layout="wide"
)

st.title("ðŸ«€ AI-Based Artery Segmentation and Stenosis Analysis")
st.caption("Experimental research dashboard")

# Load reports
summary_path = ROOT / "outputs/stenosis_analysis/final_stenosis_summary.csv"
review_path = ROOT / "outputs/stenosis_analysis/measurement_review_report.csv"
experimental_path = ROOT / "outputs/stenosis_analysis/experimental_measurements.csv"

summary = pd.read_csv(summary_path)
review = pd.read_csv(review_path)
experimental = pd.read_csv(experimental_path)

st.sidebar.title("Navigation")

section = st.sidebar.radio(
    "Select Section",
    [
        "Project Overview",
        "Stenosis Analysis",
        "Severity Distribution",
        "Candidate Visualization",
        "Manual Review"
    ]
)

if section == "Project Overview":

    st.header("Project Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Candidates", len(review))
    col2.metric("Experimental Measurements", len(experimental))
    col3.metric(
        "Mean Narrowing",
        f"{experimental['narrowing_percentage'].mean():.2f}%"
    )

    st.subheader("Measurement Status")

    status_counts = review["review_category"].value_counts()
    st.bar_chart(status_counts)

    st.info(
        "All measurements are experimental and require anatomical "
        "and clinical validation."
    )

elif section == "Stenosis Analysis":

    st.header("Stenosis Analysis")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Mean Narrowing",
        f"{experimental['narrowing_percentage'].mean():.2f}%"
    )

    col2.metric(
        "Median Narrowing",
        f"{experimental['narrowing_percentage'].median():.2f}%"
    )

    col3.metric(
        "Maximum Narrowing",
        f"{experimental['narrowing_percentage'].max():.2f}%"
    )

    st.subheader("Experimental Measurements")
    st.dataframe(
        experimental[
            ["image", "candidate_id", "narrowing_percentage", "severity"]
        ],
        use_container_width=True
    )

elif section == "Severity Distribution":

    st.header("Severity Distribution")

    severity_counts = experimental["severity"].value_counts()

    fig, ax = plt.subplots(figsize=(8, 5))
    severity_counts.plot(kind="bar", ax=ax)

    ax.set_xlabel("Severity")
    ax.set_ylabel("Number of Candidates")
    ax.set_title("Experimental Stenosis Severity Distribution")

    st.pyplot(fig)

    st.dataframe(
        severity_counts.rename("Candidate Count"),
        use_container_width=True
    )

elif section == "Candidate Visualization":

    st.header("Candidate-wise Stenosis Visualization")

    image_dir = ROOT / "outputs/stenosis_analysis/visualizations"

    image_files = sorted(image_dir.glob("*.png"))

    if image_files:

        selected_image = st.selectbox(
            "Select Candidate Visualization",
            image_files,
            format_func=lambda p: p.name
        )

        st.image(
            str(selected_image),
            caption=selected_image.name,
            use_container_width=True
        )

    else:
        st.warning("No visualization images found.")

elif section == "Manual Review":

    st.header("Candidates Requiring Manual Review")

    manual = review[
        review["review_category"] == "Manual review"
    ]

    st.metric("Manual Review Candidates", len(manual))

    st.dataframe(
        manual[
            [
                "image",
                "candidate_id",
                "narrowing_percentage",
                "measurement_status",
                "review_reason"
            ]
        ],
        use_container_width=True
    )

st.divider()

st.caption(
    "Research prototype only. Not intended for clinical diagnosis "
    "or treatment decisions."
)

