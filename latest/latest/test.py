from langchain_experimental.utilities import PythonREPL

repl = PythonREPL()
code = """python\nimport os\nos.environ[\"MPLBACKEND\"] = \"Agg\"\nimport matplotlib\nmatplotlib.use(\"Agg\")\nimport matplotlib.pyplot as plt\n\n# Data\nbanks = [\"JPMorgan Chase\", \"Bank of America\", \"Wells Fargo\", \"Goldman Sachs\", \"Citigroup\"]\nmarket_caps = [852.51, 373.90, 258.42, 248.27, 179.93]\n\n# Create bar chart\nprint(\"Bar chart of market capitalization for top 5 U.S. banks.\")\nfig, ax = plt.subplots()\nax.bar(banks, market_caps, color=['blue', 'lightblue', 'orange', 'darkgoldenrod', 'green'])\nax.set_xlabel(\"Bank\")\nax.set_ylabel(\"Market Capitalization (in billions USD)\")\nax.set_title(\"Current Market Capitalization of Top 5 U.S. Banks\")\nfig.tight_layout()\nfig.savefig(\"./chart_output.png\", dpi=200, bbox_inches=\"tight\")\nplt.close(fig)\n\nCHART_PATH: ./chart_output.png\nCHART_NOTES: JPMorgan Chase has the largest market capitalization, significantly higher than the others.\"}\n"""
result = repl.run(code)
print(result)


inputs =  {
        "input": "What is the prefix given to the end of the name to avoid confusion for the winner of the 1996 Record of the Year Grammy?",
        "gold_relevant_docs": [
            "\"Kiss from a Rose\" is a song from Seal's second eponymous album. The song was first released as a single in July 1994. Re-released in 1995, it was included on the \"Batman Forever\" film soundtrack, helping it top the charts in the US and Australia. At the 1996 Grammy Awards, it won awards for Record of the Year, Song of the Year, and Best Male Pop Vocal Performance.",
            "Cheapman Bay is a bay 4 mi wide, indenting the south coast of South Georgia close west of King Haakon Bay. The name Cheapman Strand was given to a feature in this vicinity by an American sealing expedition which visited South Georgia in 1877–78. The name was recorded as Chapman Strand and applied to this bay by Matthews in 1931. Langestrand (long beach) has been used locally for the beach at the head of the bay and appeared for the bay itself on a British Admiralty chart of 1931. However, the South Georgia Survey, 1951–52, reported that \"Langestrand\" is a descriptive term, not a placename, and is applied by sealers to at least four other beaches in South Georgia. To avoid confusion, the name Cheapman Bay has been approved for this feature and all other names rejected.",
            "Seal (sometimes referred to as Seal II to avoid confusion with the 1991 album of the same name) is the second eponymous studio album by singer Seal. The album was released in 1994 on ZTT and Sire Records and features the worldwide smash hit single \"Kiss from a Rose\".",
            "Brutus Island ( ) is a small island lying near the center of Prince Olav Harbour on the north coast of South Georgia. The descriptive name Saddle Island was given for this feature, probably by a British expedition under Ernest Shackleton, 1921–22, but the same name is used elsewhere in the Antarctic; to avoid confusion a new name has been approved for this feature. The name Brutus Island, after the hulk \"Brutus\", which was towed across with coal from South Africa by two small catchers and has for many years been moored alongside the whaling station in Prince Olav Harbour, was proposed by Harold Salvesen."
        ]
    }
outputs = rag_query(inputs["input"])

judge_prompt = (
        f"Question: {inputs['input']}\n\n"
        f"Retrieved contexts (first up to 5):\n"
        + "\n\n===\n\n".join(outputs["retrieved_contexts"][:5])
        + "\n\nRate from 0 to 1 how relevant these contexts are for answering the question. Explain briefly."
)

judge_prompt = f"""
        Question: {inputs['input']}\n\n
        Retrieved contexts (first up to 5):\n
        Rate from 0 to 1 how relevant these contexts are for answering the question. Explain briefly.
        Output format:
        {{
            'rating':<between 0 to 1>,
            'explination': <explination>
        }}
        Guidelines:
        Generate only json as output
"""
resp = answer_llm.invoke(judge_prompt).content
print(resp)
llm_response = json.loads(resp)

print({"score": llm_response["rating"],"key": "retrieval_relevance","comment": llm_response["explination"]})
# score = 0.0
# first_token = resp.strip().split()[0] if resp.strip() else ""
# try:
#     f = float(first_token)
#     score = max(0.0, min(1.0, f))
# except ValueError:
#     if "very" in resp.lower() or "not relevant" in resp.lower():
#         score = 0.8
#     else:
#         score = 0.5
#
# print({"score": score,
#         "key": "retrieval_relevance",
#         "comment": resp})