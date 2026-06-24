"""Sample teacher manual content for local testing."""

from __future__ import annotations

from pathlib import Path

from docx import Document


def build_sample_manual() -> Document:
    doc = Document()
    doc.add_heading("Teacher Manual — English for Young Learners", level=0)

    doc.add_paragraph("Lesson 1: Greetings and Introductions")

    doc.add_paragraph("0–5 minutes | Warm-up")
    doc.add_paragraph("Student: Hello! How are you?")
    doc.add_paragraph("学生: 你好！你好吗？")
    doc.add_paragraph(
        "Teacher: Greet students warmly. Model pronunciation twice, then have the class echo."
    )
    doc.add_paragraph("教师: 热情地向学生打招呼。示范两遍发音，然后全班跟读。")
    doc.add_paragraph("Keywords: greeting, hello, classroom")

    doc.add_paragraph("5–15 minutes | Vocabulary")
    doc.add_paragraph("Student: My name is Alex. Nice to meet you!")
    doc.add_paragraph("学生: 我叫 Alex。很高兴认识你！")
    doc.add_paragraph(
        "Teacher: Pair students and have them introduce themselves. Circulate and listen for clear pronunciation."
    )
    doc.add_paragraph("教师: 让学生两人一组互相介绍。巡视并纠正发音。")
    doc.add_paragraph("Keywords: name, introduction, meet")

    doc.add_paragraph("15–25 minutes | Practice")
    doc.add_paragraph("Student: What is your name?")
    doc.add_paragraph("学生: 你叫什么名字？")
    doc.add_paragraph("Student: I am fine, thank you.")
    doc.add_paragraph("学生: 我很好，谢谢。")
    doc.add_paragraph(
        "Teacher: Run a short Q&A chain. Prompt shy students with the first word."
    )
    doc.add_paragraph("教师: 进行简短问答。对害羞的学生用第一个词提示。")
    doc.add_paragraph("Keywords: question, answer, practice")

    doc.add_paragraph("Lesson 2: Numbers and Counting")
    doc.add_paragraph("0–5 minutes | Review")
    doc.add_paragraph("Student: One, two, three.")
    doc.add_paragraph("Teacher: Quick review of Lesson 1 greetings.")

    return doc


def write_sample_manual(path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    build_sample_manual().save(str(target))
    return target
