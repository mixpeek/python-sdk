"""
Mixpeek Auto-Tune Example — Learned Fusion + Interaction Feedback Loop

Demonstrates:
  1. Creating a retriever with learned fusion (multi-feature, bandit-learned weights)
  2. Executing a search query
  3. Recording user interactions to train the learned fusion model
  4. Verifying personalisation by re-querying

Before running, set your environment:

    export MIXPEEK_API_KEY="your_api_key_here"
    export MIXPEEK_NAMESPACE="your_namespace_id"
"""

from mixpeek import Mixpeek, ApiException
from mixpeek_dev.interactions import create_interaction_from_result


def main():
    try:
        client = Mixpeek()
    except ValueError as e:
        print(f"Error: {e}")
        print("Set MIXPEEK_API_KEY and MIXPEEK_NAMESPACE environment variables.")
        return

    print("Mixpeek Auto-Tune Example\n")

    # ----------------------------------------------------------------
    # 1. Create a retriever with learned fusion
    # ----------------------------------------------------------------
    print("1. Creating retriever with learned fusion...")

    retriever_config = {
        "name": "auto_tune_demo",
        "stages": [
            {
                "stage_type": "search",
                "stage_id": "multi_feature_search",
                "config": {
                    "queries": [
                        {
                            "feature_uri": "mixpeek://text-embedding@latest/description",
                            "query_input": {"type": "text", "value": "INPUT.query"},
                        },
                        {
                            "feature_uri": "mixpeek://text-embedding@latest/title",
                            "query_input": {"type": "text", "value": "INPUT.query"},
                        },
                    ],
                    "parameters": {
                        "limit": 20,
                        "fusion_strategy": {
                            "fusion": "learned",
                            "learning_config": {
                                "context_features": ["INPUT.user_id"],
                                "reward_signal": "click",
                            },
                        },
                    },
                },
            }
        ],
    }

    try:
        retriever = client.retrievers.create(**retriever_config)
        retriever_id = retriever["retriever_id"]
        print(f"   Created retriever: {retriever_id}")
    except ApiException as e:
        print(f"   Error creating retriever: {e.reason}")
        return

    # ----------------------------------------------------------------
    # 2. Execute a search query
    # ----------------------------------------------------------------
    print("\n2. Executing search query...")

    user_id = "user_123"
    session_id = "sess_abc"
    query = "comfortable running shoes"

    try:
        results = client.retrievers.execute(
            retriever_id,
            inputs={
                "query": query,
                "user_id": user_id,
                "session_id": session_id,
            },
        )
        documents = results.get("documents", [])
        print(f"   Got {len(documents)} results")
        for i, doc in enumerate(documents[:5]):
            score = doc.get("score", 0)
            doc_id = doc.get("document_id", "?")
            print(f"   [{i}] {doc_id} (score: {score:.4f})")
    except ApiException as e:
        print(f"   Search error: {e.reason}")
        return

    if not documents:
        print("   No documents returned. Add data to your collection first.")
        return

    # ----------------------------------------------------------------
    # 3. Record a user interaction (click on 3rd result)
    # ----------------------------------------------------------------
    print("\n3. Recording interaction (click on result #2)...")

    clicked_index = 2 if len(documents) > 2 else 0
    try:
        interaction = create_interaction_from_result(
            client=client,
            retriever_id=retriever_id,
            result=documents[clicked_index],
            interaction_type=["click"],
            position=clicked_index,
            user_id=user_id,
            session_id=session_id,
            execution_response=results,
            query_snapshot={"query": query},
        )
        print(f"   Recorded interaction: {interaction.get('interaction_id', '?')}")
    except Exception as e:
        print(f"   Interaction error: {e}")

    # ----------------------------------------------------------------
    # 4. Re-query to see personalised results
    # ----------------------------------------------------------------
    print("\n4. Re-querying with same user (weights should start adapting)...")

    try:
        results2 = client.retrievers.execute(
            retriever_id,
            inputs={
                "query": query,
                "user_id": user_id,
                "session_id": session_id,
            },
        )
        documents2 = results2.get("documents", [])
        print(f"   Got {len(documents2)} results")
        for i, doc in enumerate(documents2[:5]):
            score = doc.get("score", 0)
            doc_id = doc.get("document_id", "?")
            print(f"   [{i}] {doc_id} (score: {score:.4f})")
    except ApiException as e:
        print(f"   Re-query error: {e.reason}")

    # ----------------------------------------------------------------
    # 5. Clean up
    # ----------------------------------------------------------------
    print("\n5. Cleaning up...")
    try:
        client.retrievers.delete(retriever_id)
        print(f"   Deleted retriever: {retriever_id}")
    except ApiException as e:
        print(f"   Cleanup error: {e.reason}")

    print("\nAuto-Tune demo complete!")
    print("\nThe learned fusion model improves over time as more interactions")
    print("are recorded. In production, weights adapt per-user based on the")
    print("context_features configured in learning_config.")


if __name__ == "__main__":
    main()
