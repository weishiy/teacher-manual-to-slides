from manual_to_slides.utils.text import extract_student_response_line


def test_extract_student_response_line():
    assert extract_student_response_line("学生：It is in the bag.") == "It is in the bag."
    assert extract_student_response_line("学生必须回答：It is on the table.") == "It is on the table."
