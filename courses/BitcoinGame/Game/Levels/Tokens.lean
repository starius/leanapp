import Game.Levels.Tokens.L01
import Game.Levels.Tokens.L02
import Game.Levels.Tokens.L03
import Game.Levels.Tokens.L04

World "Tokens"
Title "Script bytes"

Introduction "Why can one byte mean either a number or a command? It depends on where a reader encounters it. Bitcoin’s small programming language is called **Script**. A script is stored as bytes. A node can store an output’s script before anyone tries to execute it.

An instruction begins with an **opcode**, a byte that selects an operation. Some instructions also carry data. A **push** puts one item on a stack, a list where the most recently added item is read first.

Look at `[1, 82]`. The first byte says to take one data byte, so the 82 is data. In `[82]` there is no such prefix. The same 82 is now a command. We will separate the instructions before running them."
