# A CIK in a path, ASCII digits only:
# `\d` would also accept other scripts' digits
CIK_PATTERN = r"^[0-9]{1,10}$"
CIK_DESCRIPTION = "1 to 10 digits, zero-padded or not"
