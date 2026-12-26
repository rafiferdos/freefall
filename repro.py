from freefall.commands import parse_line

for line in ["answer The menu is at the top", "answer 42", "answer 3 emails are unread", 'answer 10 20 "Here"', "answer 10 20"]:
    p = parse_line(line)
    print(f"{line:32}", "REFUSED" if type(p).__name__ == "Rejected" else p.args)
