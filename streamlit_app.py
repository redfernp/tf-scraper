import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import streamlit as st
from timeform_tips import URL, page_date, parse_tips

st.set_page_config(page_title="Timeform Tip Sheet Scraper", layout="centered")
st.title("Timeform Tip Sheet Scraper")

st.markdown(
    f"""
Timeform now blocks automatic scraping, so paste the page in instead:

1. Open the [Timeform tip sheet]({URL}) in your browser and wait for it to load.
   Check the date at the top is the day you want.
2. Press **Ctrl+U** to view the page source, then **Ctrl+A** and **Ctrl+C** to copy it all.
3. Paste it into the box below and click **Get Tips**.
"""
)

pasted = st.text_area("Page source", height=200, placeholder="Paste the page source here")

if st.button("Get Tips", type="primary"):
    if not pasted.strip():
        st.warning("Paste the page source into the box first.")
        st.stop()

    tips = parse_tips(pasted)

    if not tips:
        st.warning(
            "No tips found in what you pasted. Make sure you copied the page source "
            "(Ctrl+U) after the page finished loading, not the 'checking you're not a bot' screen."
        )
    else:
        day = page_date(pasted)
        if day:
            st.info(f"Tips for **{day}**")
        # Build HTML for display and WordPress copy-paste
        html_lines = []
        for meeting in tips:
            html_lines.append(f"<strong>{meeting['meeting'].upper()}</strong>")
            for race in meeting["races"]:
                html_lines.append(f"{race['time']} {race['horse']} {race['odds']}")
            html_lines.append("")
        html_output = "<br>".join(html_lines).strip()
        copy_text = "\n".join(html_lines).strip()

        st.markdown(html_output, unsafe_allow_html=True)

        st.divider()
        st.subheader("Copy for WordPress")
        st.code(copy_text, language="html")

        # Send email
        try:
            app_password = st.secrets["GMAIL_APP_PASSWORD"]
            email_from = st.secrets["EMAIL_FROM"]
            email_to = st.secrets["EMAIL_TO"]
        except (KeyError, FileNotFoundError):
            app_password = email_from = email_to = ""

        if app_password and email_from and email_to:
            with st.spinner("Sending email..."):
                msg = MIMEMultipart("alternative")
                msg["Subject"] = "Timeform C4 + Irish Tips"
                msg["From"] = email_from
                msg["To"] = email_to

                # Plain text version
                plain_lines = []
                for meeting in tips:
                    plain_lines.append(meeting["meeting"].upper())
                    for race in meeting["races"]:
                        plain_lines.append(f"{race['time']} {race['horse']} {race['odds']}")
                    plain_lines.append("")
                plain_text = "\n".join(plain_lines).strip()
                msg.attach(MIMEText(plain_text, "plain"))

                # HTML version with bold meeting names
                msg.attach(MIMEText(html_output, "html"))

                try:
                    with smtplib.SMTP("smtp.gmail.com", 587) as server:
                        server.starttls()
                        server.login(email_from, app_password)
                        server.sendmail(email_from, email_to.split(","), msg.as_string())
                    st.success("Email sent to jpredfern1979@gmail.com and hushrc@gmail.com")
                except Exception as e:
                    st.error(f"Failed to send email: {e}")
        else:
            st.warning("Email credentials not configured in .streamlit/secrets.toml")
