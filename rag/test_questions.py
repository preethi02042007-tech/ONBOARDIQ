
from rag.rag_pipeline import ask_company_policy


questions = [
    (
        "How does Wipro support employee learning, skill development, "
        "leadership development, and career growth?"
    )
]


if __name__ == "__main__":

    print("=" * 70)
    print("ONBOARDIQ - IMPROVED LEARNING AND DEVELOPMENT TEST")
    print("=" * 70)

    for question in questions:

        print("\nQUESTION:")
        print(question)

        print("\nPROCESSING...")
        result = ask_company_policy(question, top_k=5)

        print("\nANSWER:")
        print(result["answer"])

        print("\nRETRIEVED SOURCES:")

        if result["sources"]:
            for source in result["sources"]:
                print(
                    f"- Document: {source['document']} "
                    f"| Page: {source['page']}"
                )
        else:
            print("No relevant sources found.")

        print("\n" + "=" * 70)
        print("TEST COMPLETED")
        print("=" * 70)
