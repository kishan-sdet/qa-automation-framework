"""Light load test against a public API. Keep user counts low: it is a shared demo service."""
from locust import HttpUser, between, task


class PostsUser(HttpUser):
    wait_time = between(1, 3)

    @task(3)
    def list_posts(self):
        self.client.get("/posts")

    @task(2)
    def get_one_post(self):
        self.client.get("/posts/1", name="/posts/[id]")

    @task(1)
    def create_post(self):
        self.client.post("/posts", json={"title": "load", "body": "test", "userId": 1})
