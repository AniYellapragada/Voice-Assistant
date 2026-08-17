// Files & Projects Agent — watches project directories for changes and flags
// ones that have gone stale, same as before, but now exposes that as an HTTP
// service (POST /command, same contract as System Control and Games) instead
// of only printing to stdout, so the orchestrator can actually call it.
// Polls rather than using OS file-events APIs so it stays dependency-free
// (stdlib only); swap in fsnotify later if polling latency ever matters.
package main

import (
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"time"
)

type projectStatus struct {
	Path         string    `json:"path"`
	LastModified time.Time `json:"last_modified"`
	StaleDays    int       `json:"stale_days"`
	Stale        bool      `json:"stale"`
}

type commandRequest struct {
	Text string `json:"text"`
}

var (
	mu     sync.RWMutex
	latest []projectStatus
)

func latestModTime(root string) (time.Time, error) {
	var latest time.Time
	err := filepath.Walk(root, func(path string, info os.FileInfo, err error) error {
		if err != nil {
			return nil // skip unreadable entries rather than aborting the whole walk
		}
		if info.IsDir() && (info.Name() == "node_modules" || info.Name() == ".git" || info.Name() == "__pycache__") {
			return filepath.SkipDir
		}
		if !info.IsDir() && info.ModTime().After(latest) {
			latest = info.ModTime()
		}
		return nil
	})
	return latest, err
}

func scan(watchRoot string, staleAfterDays int) ([]projectStatus, error) {
	entries, err := os.ReadDir(watchRoot)
	if err != nil {
		return nil, err
	}
	var results []projectStatus
	for _, entry := range entries {
		if !entry.IsDir() {
			continue
		}
		projectPath := filepath.Join(watchRoot, entry.Name())
		lastMod, err := latestModTime(projectPath)
		if err != nil {
			continue
		}
		staleDays := int(time.Since(lastMod).Hours() / 24)
		results = append(results, projectStatus{
			Path:         projectPath,
			LastModified: lastMod,
			StaleDays:    staleDays,
			Stale:        staleDays >= staleAfterDays,
		})
	}
	return results, nil
}

func pollLoop(watchRoot string, staleAfterDays int, interval time.Duration) {
	for {
		results, err := scan(watchRoot, staleAfterDays)
		if err != nil {
			log.Printf("scan failed: %v", err)
		} else {
			mu.Lock()
			latest = results
			mu.Unlock()
		}
		time.Sleep(interval)
	}
}

func summarize(projects []projectStatus) string {
	if len(projects) == 0 {
		return "No project subfolders found to watch."
	}
	var stale []string
	for _, p := range projects {
		if p.Stale {
			stale = append(stale, fmt.Sprintf("%s (%d days)", filepath.Base(p.Path), p.StaleDays))
		}
	}
	if len(stale) == 0 {
		return fmt.Sprintf("%d project(s) tracked, all active.", len(projects))
	}
	return fmt.Sprintf("%d project(s) tracked. Stale: %s.", len(projects), strings.Join(stale, ", "))
}

func handleCommand(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		w.WriteHeader(http.StatusNotFound)
		return
	}
	body, err := io.ReadAll(r.Body)
	if err != nil {
		w.WriteHeader(http.StatusBadRequest)
		return
	}
	var req commandRequest
	_ = json.Unmarshal(body, &req) // text is currently unused — every request gets the same status summary

	mu.RLock()
	projects := latest
	mu.RUnlock()

	resp := map[string]any{
		"agent":    "files_projects",
		"reply":    summarize(projects),
		"projects": projects,
	}
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(resp)
}

func main() {
	watchRoot := "."
	if len(os.Args) >= 2 {
		watchRoot = os.Args[1]
	}
	staleAfter := 14
	interval := 5 * time.Minute

	go pollLoop(watchRoot, staleAfter, interval)

	// One synchronous scan before serving, so the first request after
	// startup doesn't answer with an empty cache.
	if results, err := scan(watchRoot, staleAfter); err == nil {
		mu.Lock()
		latest = results
		mu.Unlock()
	}

	http.HandleFunc("/command", handleCommand)
	addr := "localhost:5102"
	log.Printf("Files & Projects Agent listening on http://%s (watching %s)", addr, watchRoot)
	log.Fatal(http.ListenAndServe(addr, nil))
}
