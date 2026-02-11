# 🐚 Mini Unix Shell (C | Linux Systems Programming)

![Mini Unix Shell Logo](docs/screenshots/A_vector-style_digital_logo_for_a_"Mini_Unix_Shell.png)
[![Language](https://img.shields.io/badge/Language-C-blue)](https://en.wikipedia.org/wiki/C_(programming_language))
[![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20Unix-informational)](https://www.kernel.org/)
[![Build](https://img.shields.io/badge/Build-GCC-success)](https://gcc.gnu.org/)
[![License](https://img.shields.io/github/license/TANVEER-SINGH89/MINI-UNIX-SHELL)](LICENSE)
[![Stars](https://img.shields.io/github/stars/TANVEER-SINGH89/MINI-UNIX-SHELL?style=social)](https://github.com/TANVEER-SINGH89/MINI-UNIX-SHELL/stargazers)

## Overview
**Mini Unix Shell** is a lightweight Unix-like command-line shell implemented in C. This project simulates core functionalities of a Unix shell while maintaining simplicity for educational purposes. The shell provides basic command execution along with advanced features like **command history, piping, and I/O redirection**.

This project is ideal for **students and beginners** who want to understand how Unix shells work under the hood and how processes, pipes, and redirection are handled in a Unix environment.

---

## Features

### **Basic Features**
- Execute standard Unix commands (e.g., `ls`, `pwd`, `echo`, `cat`, etc.)
- Handles internal shell commands like `cd` and `exit`.
- Provides a prompt (`mini-shell>`) to enter commands.

### **Advanced Features (Level 3)**
1. **Command History**
   - Stores previously executed commands.
   - Navigate using the up and down arrow keys.
   - View history by typing `history`.

2. **Piping (`|`)**
   - Allows output of one command to be input for another.
   - Example:  
     ```bash
     ls -l | grep "txt"
     ```

3. **Redirection**
   - **Output Redirection (`>` and `>>`)**  
     Write output to a file instead of the console.  
     Example:  
     ```bash
     echo "Hello World" > output.txt
     ```
   - **Input Redirection (`<`)**  
     Read input from a file instead of the keyboard.  
     Example:  
     ```bash
     wc -l < input.txt
     ```

4. **Multiple Commands**
   - Execute multiple commands separated by `;` in a single line.  
     Example:  
     ```bash
     pwd; ls; echo "Done"
     ```

5. **Background Execution**
   - Run processes in the background using `&`.  
     Example:  
     ```bash
     sleep 10 &
     ```

6. **Supports Signal Handling**
   - Handles `Ctrl+C` and other interrupts gracefully without terminating the shell unexpectedly.

---

## Installation

1. **Clone the Repository**
   ```bash
   git clone https://github.com/your-username/mini-unix-shell.git
   cd mini-unix-shell
