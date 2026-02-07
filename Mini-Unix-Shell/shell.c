#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <readline/readline.h>
#include <readline/history.h>

#define MAX_ARGS 64
#define DELIM " \t\r\n\a"

// ---------- Function to parse arguments ----------
int parse_args(char* input, char** args) {
    int i = 0;
    args[i] = strtok(input, DELIM);
    while (args[i] != NULL) {
        i++;
        args[i] = strtok(NULL, DELIM);
    }
    return i;
}

// ---------- Execute command ----------
void execute_command(char** args, int background) {
    pid_t pid = fork();
    if (pid < 0) {
        perror("Fork failed");
        return;
    }

    if (pid == 0) {
        // I/O redirection
        for (int i = 0; args[i] != NULL; i++) {
            if (strcmp(args[i], ">") == 0) {
                int fd = open(args[i + 1], O_WRONLY | O_CREAT | O_TRUNC, 0644);
                dup2(fd, STDOUT_FILENO);
                close(fd);
                args[i] = NULL;
            } else if (strcmp(args[i], ">>") == 0) {
                int fd = open(args[i + 1], O_WRONLY | O_CREAT | O_APPEND, 0644);
                dup2(fd, STDOUT_FILENO);
                close(fd);
                args[i] = NULL;
            } else if (strcmp(args[i], "<") == 0) {
                int fd = open(args[i + 1], O_RDONLY);
                dup2(fd, STDIN_FILENO);
                close(fd);
                args[i] = NULL;
            }
        }

        if (execvp(args[0], args) == -1) {
            perror("Command not found");
        }
        exit(EXIT_FAILURE);
    } else {
        if (!background) {
            waitpid(pid, NULL, 0);
        } else {
            printf("Process running in background with PID %d\n", pid);
        }
    }
}

// ---------- Main Shell ----------
int main() {
    char* input;
    char* args[MAX_ARGS];

    // Load history file
    using_history();
    read_history(".myshell_history");

    while (1) {
        // Colored prompt
        input = readline("\033[1;32mmini-shell>\033[0m ");
        if (!input) {
            printf("\n");
            break;
        }

        if (strlen(input) > 0) {
            add_history(input);
        }

        // Save to persistent history
        write_history(".myshell_history");

        // Check for command chaining ';'
        char* commands[64];
        int i = 0;
        commands[i] = strtok(input, ";");
        while (commands[i] != NULL) {
            i++;
            commands[i] = strtok(NULL, ";");
        }

        for (int j = 0; j < i; j++) {
            char* cmd = commands[j];
            int background = 0;

            if (strchr(cmd, '&')) {
                background = 1;
                char* pos = strchr(cmd, '&');
                *pos = '\0';
            }

            int argc = parse_args(cmd, args);
            if (argc == 0) continue;

            // Built-in exit
            if (strcmp(args[0], "exit") == 0) {
                printf("Exiting shell...\n");
                free(input);
                exit(0);
            }

            // Built-in cd
            if (strcmp(args[0], "cd") == 0) {
                if (args[1] == NULL) {
                    fprintf(stderr, "cd: missing argument\n");
                } else if (chdir(args[1]) != 0) {
                    perror("cd");
                }
                continue;
            }

            // Built-in history
            if (strcmp(args[0], "history") == 0) {
                HIST_ENTRY** hist_list = history_list();
                if (hist_list) {
                    for (int k = 0; hist_list[k]; k++)
                        printf("%d %s\n", k + history_base, hist_list[k]->line);
                }
                continue;
            }

            // Pipes check
            int pipe_pos = -1;
            for (int k = 0; args[k] != NULL; k++) {
                if (strcmp(args[k], "|") == 0) {
                    pipe_pos = k;
                    break;
                }
            }

            if (pipe_pos != -1) {
                int fd[2];
                pipe(fd);
                args[pipe_pos] = NULL;

                pid_t pid1 = fork();
                if (pid1 == 0) {
                    dup2(fd[1], STDOUT_FILENO);
                    close(fd[0]);
                    close(fd[1]);
                    execvp(args[0], args);
                    perror("Command not found");
                    exit(EXIT_FAILURE);
                }

                pid_t pid2 = fork();
                if (pid2 == 0) {
                    dup2(fd[0], STDIN_FILENO);
                    close(fd[0]);
                    close(fd[1]);
                    execvp(args[pipe_pos + 1], &args[pipe_pos + 1]);
                    perror("Command not found");
                    exit(EXIT_FAILURE);
                }

                close(fd[0]);
                close(fd[1]);
                waitpid(pid1, NULL, 0);
                waitpid(pid2, NULL, 0);
            } else {
                execute_command(args, background);
            }
        }

        free(input);
    }

    return 0;
}
