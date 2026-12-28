package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"
	"time"
)

var found []string

// Show keeps what the step found, to be printed after its name.
func Show(what ...any) {
	var words []string
	for _, w := range what {
		if s, ok := w.(string); ok {
			words = append(words, s)
		} else if raw, err := json.Marshal(w); err == nil {
			words = append(words, string(raw))
		} else {
			words = append(words, fmt.Sprint(w))
		}
	}
	found = append(found, "  "+strings.Join(words, " "))
}

// Code is the SQLSTATE of an error, however deep the library hides it.
func Code(err error) string {
	var state interface{ SQLState() string }
	if errors.As(err, &state) {
		return state.SQLState()
	}
	return fmt.Sprintf("%T", err)
}

// Step runs one step. If it fails, the others still run.
func Step(name string, work func() error) {
	_ = os.WriteFile(os.Getenv("STEP_FILE"), []byte(name), 0o666)
	found = nil
	done := make(chan error, 1)
	go func() {
		defer func() {
			if p := recover(); p != nil {
				done <- fmt.Errorf("panic: %v", p)
			}
		}()
		done <- work()
	}()
	select {
	case err := <-done:
		if err != nil {
			fmt.Fprintf(os.Stderr, "step %s: %v\n", name, err)
			said := strings.Join(strings.Fields(err.Error()), " ")
			fmt.Printf("step %s: %s %.300s\n", name, Code(err), said)
			return
		}
		fmt.Printf("step %s: ok\n", name)
		for _, line := range found {
			fmt.Println(line)
		}
	case <-time.After(30 * time.Second):
		fmt.Printf("step %s: TIMEOUT no answer in 30 s\n", name)
	}
}

// Refused expects an error and shows its SQLSTATE.
func Refused(err error) {
	if err == nil {
		Show("not refused")
	} else {
		Show("refused", Code(err))
	}
}

// First gives the first error, for steps that ask several things.
func First(errs ...error) error {
	for _, err := range errs {
		if err != nil {
			return err
		}
	}
	return nil
}
