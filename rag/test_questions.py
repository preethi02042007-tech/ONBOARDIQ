from rag.rag_pipeline import ask_company_policy


questions = [
    "What employee wellbeing initiatives does Wipro describe?",
    "What does Wipro report about employee learning and development?",
    "What does Wipro disclose about diversity and inclusion?",
    "What is Wipro's exact monthly salary for a fresher software engineer?",
    "What is the company's official password reset procedure?"
]


if __name__ == "__main__":

    for question in questions:

        print("\n" + "=" * 60)
        print("QUESTION:", question)

        result = ask_company_policy(question)

        print("\nANSWER:")
        print(result["answer"])

        print("\nRETRIEVED SOURCES:")

        for source in result["sources"]:
            print(
                f"- {source['document']} "
                f"(Page {source['page']})"
            )
