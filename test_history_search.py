from database import search_test_case_history

keyword = "register"

results = search_test_case_history(keyword)

print(f"Search keyword: {keyword}")
print(f"Number of results: {len(results)}")
print("-" * 50)

for record in results:
    print(f"History ID: {record['id']}")
    print(f"Requirement: {record['requirement']}")
    print("-" * 50)