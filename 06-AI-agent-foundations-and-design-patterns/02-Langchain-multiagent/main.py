from src.pipelines.pipeline import run_research_pipeline

topic = "what is the impact of AI on jobs in 2027"
run_research_pipeline(topic=topic)

# from src.tools.tools import web_search
# result = web_search.invoke("what is AI")
# print(result)

# from src.agents.agents import build_search_agent
# result = build_search_agent.invoke({"messages":[{"role":"user","content":"what is AI"}]})
# for msg in result['messages']:
#     print(msg.pretty_print())
# print(result['messages'][-2].content)