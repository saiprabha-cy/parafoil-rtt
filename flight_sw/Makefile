CC ?= gcc
CFLAGS = -std=c11 -Wall -Wextra -Werror -O2
LDLIBS = -lm

test: fsm.c fsm.h test_fsm.c
	$(CC) $(CFLAGS) fsm.c test_fsm.c -o test_fsm $(LDLIBS)
	./test_fsm

clean:
	rm -f test_fsm test_fsm.exe
