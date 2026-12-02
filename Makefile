CC = cc
CFLAGS = -O2 -std=c11 -Wall -Wextra -Wpedantic

.PHONY: all run clean
all: build/regression

build/regression: src/regression.c
	mkdir -p build
	$(CC) $(CFLAGS) $< -lm -o $@

run: build/regression
	mkdir -p results
	./build/regression data/processed/model_input.csv results

clean:
	$(RM) build/regression
