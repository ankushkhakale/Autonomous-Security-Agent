package main

import (
	"bytes"
	"context"
	"encoding/json"
	"log"
	"net/http"
	"os"
	"time"

	"github.com/elastic/go-elasticsearch/v8"
	"github.com/gin-gonic/gin"
)

// Data models corresponding to the Pydantic schemas

type TimeRange struct {
	Start *time.Time `json:"start,omitempty"`
	End   *time.Time `json:"end,omitempty"`
}

// LogEvent uses a custom UnmarshalJSON to handle both fixed fields and arbitrary extra fields.
type LogEvent struct {
	Timestamp   time.Time              `json:"timestamp"`
	EventType   string                 `json:"event_type"`
	Action      string                 `json:"action"`
	User        string                 `json:"user"`
	SrcIP       *string                `json:"src_ip,omitempty"`
	DestIP      *string                `json:"dest_ip,omitempty"`
	Port        *int                   `json:"port,omitempty"`
	DestPort    *int                   `json:"dest_port,omitempty"`
	Command     *string                `json:"command,omitempty"`
	CommandLine *string                `json:"command_line,omitempty"`
	FilePath    *string                `json:"file_path,omitempty"`
	BytesRead   *int                   `json:"bytes_read,omitempty"`
	BytesSent   *int                   `json:"bytes_sent,omitempty"`
	ProcessName *string                `json:"process_name,omitempty"`
	Protocol    *string                `json:"protocol,omitempty"`
	ExtraFields map[string]interface{} `json:"-"`
}

func (le *LogEvent) UnmarshalJSON(data []byte) error {
	// First, unmarshal into a map to capture all fields.
	var raw map[string]interface{}
	if err := json.Unmarshal(data, &raw); err != nil {
		return err
	}

	// Create a temporary struct with the same fields to unmarshal known fields.
	type TempLogEvent LogEvent
	var temp TempLogEvent

	// Unmarshal again into the temporary struct. This populates the known fields.
	if err := json.Unmarshal(data, &temp); err != nil {
		return err
	}
	*le = LogEvent(temp)

	// Now, iterate over the raw map and collect the extra fields.
	le.ExtraFields = make(map[string]interface{})
	knownFields := map[string]bool{
		"timestamp": true, "event_type": true, "action": true, "user": true,
		"src_ip": true, "dest_ip": true, "port": true, "dest_port": true,
		"command": true, "command_line": true, "file_path": true,
		"bytes_read": true, "bytes_sent": true, "process_name": true, "protocol": true,
	}

	for key, value := range raw {
		if _, found := knownFields[key]; !found {
			le.ExtraFields[key] = value
		}
	}

	return nil
}


// MarshalJSON is needed to include the ExtraFields in the final output
func (le *LogEvent) MarshalJSON() ([]byte, error) {
    type Alias LogEvent
    
    // Create a map from the struct
    data, err := json.Marshal(&struct{
        *Alias
    }{
        Alias: (*Alias)(le),
    })
    if err != nil {
        return nil, err
    }

    m := make(map[string]interface{})
    if err := json.Unmarshal(data, &m); err != nil {
        return nil, err
    }

    // Add the extra fields
    for k, v := range le.ExtraFields {
        m[k] = v
    }

    return json.Marshal(m)
}


type SearchLogsOutput struct {
	Hits  []LogEvent `json:"hits"`
	Total int        `json:"total"`
}

type SearchLogsRequest struct {
	Query     string                 `json:"query"`
	TimeRange *TimeRange             `json:"time_range,omitempty"`
	Filters   map[string]interface{} `json:"filters,omitempty"`
}

var esClient *elasticsearch.Client

func main() {
	var err error
	esURL := os.Getenv("ELASTICSEARCH_URL")
	if esURL == "" {
		esURL = "http://elasticsearch:9200"
	}

	cfg := elasticsearch.Config{
		Addresses: []string{esURL},
	}
	esClient, err = elasticsearch.NewClient(cfg)
	if err != nil {
		log.Fatalf("Error creating the client: %s", err)
	}

	r := gin.Default()
	r.GET("/healthz", func(c *gin.Context) {
		log.Println("Health check endpoint called on MCP server")
		c.JSON(http.StatusOK, gin.H{"status": "ok"})
	})
	r.POST("/tools/search_logs", searchLogsHandler)

	log.Println("Starting Go MCP server on :8080")
	if err := r.Run(":8080"); err != nil {
		log.Fatalf("Failed to run server: %v", err)
	}
}

func searchLogsHandler(c *gin.Context) {
	var req SearchLogsRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "Invalid request: " + err.Error()})
		return
	}

	// Build Elasticsearch query
	var esQuery map[string]interface{}
	mustClauses := []map[string]interface{}{}

	if req.Query != "" {
		mustClauses = append(mustClauses, map[string]interface{}{"query_string": map[string]interface{}{"query": req.Query}})
	}

	if req.TimeRange != nil {
		rangeFilter := make(map[string]interface{})
		if req.TimeRange.Start != nil {
			rangeFilter["gte"] = req.TimeRange.Start
		}
		if req.TimeRange.End != nil {
			rangeFilter["lte"] = req.TimeRange.End
		}
		if len(rangeFilter) > 0 {
			mustClauses = append(mustClauses, map[string]interface{}{"range": map[string]interface{}{"timestamp": rangeFilter}})
		}
	}

	if len(req.Filters) > 0 {
		for k, v := range req.Filters {
			mustClauses = append(mustClauses, map[string]interface{}{"match": {k: v}})
		}
	}

	if len(mustClauses) > 0 {
		esQuery = map[string]interface{}{"bool": map[string]interface{}{"must": mustClauses}}
	} else {
		esQuery = map[string]interface{}{"match_all": map[string]interface{}{}}
	}

	queryBytes, err := json.Marshal(esQuery)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": "Failed to build query: " + err.Error()})
		return
	}

	// Execute search
	res, err := esClient.Search(
		esClient.Search.WithContext(context.Background()),
		esClient.Search.WithIndex("logs"),
		esClient.Search.WithBody(bytes.NewReader(queryBytes)),
		esClient.Search.WithSize(100),
		esClient.Search.WithTrackTotalHits(true),
	)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": "Elasticsearch query failed: " + err.Error()})
		return
	}
	defer res.Body.Close()

	if res.IsError() {
		var e map[string]interface{}
		if err := json.NewDecoder(res.Body).Decode(&e); err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"error": "Error parsing the Elasticsearch error response"})
			return
		}
		c.JSON(http.StatusInternalServerError, gin.H{"error": e})
		return
	}

	var r map[string]interface{}
	if err := json.NewDecoder(res.Body).Decode(&r); err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": "Error parsing the Elasticsearch response body"})
		return
	}

	// Extract hits
	var output SearchLogsOutput
	hits, ok := r["hits"].(map[string]interface{})
	if !ok {
		c.JSON(http.StatusOK, SearchLogsOutput{Hits: []LogEvent{}, Total: 0})
		return
	}

	if total, ok := hits["total"].(map[string]interface{}); ok {
		if val, ok := total["value"].(float64); ok {
			output.Total = int(val)
		}
	}

	hitSlice, ok := hits["hits"].([]interface{})
	if !ok {
		c.JSON(http.StatusOK, SearchLogsOutput{Hits: []LogEvent{}, Total: output.Total})
		return
	}
	
	for _, hit := range hitSlice {
		sourceBytes, err := json.Marshal(hit.(map[string]interface{})["_source"])
		if err != nil {
			log.Printf("Error marshaling hit source: %v", err)
			continue
		}

		var logEvent LogEvent
		if err := json.Unmarshal(sourceBytes, &logEvent); err != nil {
			log.Printf("Error unmarshaling log event: %v", err)
			continue
		}
		output.Hits = append(output.Hits, logEvent)
	}

	// The python server returns a json string in a text field, so we emulate that
	responseText, err := json.Marshal(output)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": "Failed to serialize final output"})
		return
	}

	c.JSON(http.StatusOK, gin.H{"text": string(responseText)})
}
