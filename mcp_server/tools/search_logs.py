import os
import json
from typing import Optional, Dict, Any
from elasticsearch import AsyncElasticsearch
from mcp_server.schemas.logs import TimeRange, LogEvent, SearchLogsOutput

ES_URL = os.environ.get("ELASTICSEARCH_URL", "http://elasticsearch:9200")
es_client = AsyncElasticsearch(ES_URL)

async def search_logs_impl(query: str, time_range: Optional[Dict[str, Any]] = None, filters: Optional[Dict[str, Any]] = None) -> SearchLogsOutput:
    """
    Searches Elasticsearch logs based on query, time range, and filters.
    """
    es_query = {
        "bool": {
            "must": []
        }
    }
    
    if query:
        es_query["bool"]["must"].append({
            "query_string": {
                "query": query
            }
        })
    
    if time_range:
        range_filter = {}
        start = time_range.get("start")
        end = time_range.get("end")
        if start:
            range_filter["gte"] = start
        if end:
            range_filter["lte"] = end
        if range_filter:
            es_query["bool"]["must"].append({
                "range": {
                    "timestamp": range_filter
                }
            })
            
    if filters:
        for k, v in filters.items():
            es_query["bool"]["must"].append({
                "match": {
                    k: v
                }
            })
            
    if not es_query["bool"]["must"]:
        es_query = {"match_all": {}}

    res = await es_client.search(index="logs", query=es_query, size=100)
    
    hits = []
    for hit in res["hits"]["hits"]:
        source = hit["_source"]
        hits.append(LogEvent(**source))
        
    return SearchLogsOutput(hits=hits, total=res["hits"]["total"]["value"])
