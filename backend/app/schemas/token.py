#
# EPITECH PROJECT, 2026
# Projects
# File description:
# token.py
#


from pydantic import BaseModel


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
