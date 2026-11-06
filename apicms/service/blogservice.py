from datetime import datetime
from fastapi import HTTPException
import mysql.connector

from apicms.models.blog_model import BlogCreate, BlogUpdate
from apicms.repository.blogrepository import BlogRepository
from apicms.service.staticpageservice import (
    StaticPageGenerationError,
    StaticPageService,
)


class BlogService:

    @staticmethod
    def validate_auth(authorization: str):
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=401,
                detail="No autorizado. Requiere Token de Admin.",
            )

    @staticmethod
    def get_all_blogs(category: str = None):
        return BlogRepository.get_all(category)

    @staticmethod
    def get_blog_by_id(blog_id: int):
        blog = BlogRepository.get_by_id(blog_id)
        if not blog:
            raise HTTPException(status_code=404, detail="Blog no encontrado")
        return blog

    @staticmethod
    def create_blog(blog: BlogCreate, authorization: str):
        BlogService.validate_auth(authorization)

        slug = blog.title.lower().strip().replace(" ", "-")
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cat_row = BlogRepository.get_category_by_name(blog.category)
        if cat_row:
            category_id = cat_row["id"]
        else:
            cat_slug = blog.category.lower().strip().replace(" ", "-")
            category_id = BlogRepository.create_category(
                blog.category, cat_slug
            )

        user_id = 1
        try:
            new_id = BlogRepository.create_blog(
                blog.title,
                slug,
                category_id,
                blog.image_url,
                blog.description,
                user_id,
                now,
            )
        except mysql.connector.Error as err:
            if err.errno == 1062:
                raise HTTPException(
                    status_code=409,
                    detail="Ya existe un blog con ese título (slug duplicado).",
                )
            raise HTTPException(
                status_code=500, detail=f"Error interno: {err}"
            )

        result = {
            "id": new_id,
            "title": blog.title,
            "slug": slug,
            "category": blog.category,
            "image_url": blog.image_url,
            "description": blog.description,
            "created_at": now,
        }
        try:
            result["static_url"] = StaticPageService.publish_blog(result)
        except StaticPageGenerationError as err:
            result["static_generation_error"] = str(err)
        return result

    @staticmethod
    def update_blog(blog_id: int, blog_data: BlogUpdate, authorization: str):
        BlogService.validate_auth(authorization)

        existing = BlogRepository.get_by_id(blog_id)
        if not existing:
            raise HTTPException(status_code=404, detail="Blog no encontrado")

        new_title = blog_data.title or existing["title"]
        new_slug = new_title.lower().strip().replace(" ", "-")
        new_desc = blog_data.description or existing["description"]
        new_img = (
            blog_data.image_url
            if blog_data.image_url is not None
            else existing["image_url"]
        )

        if blog_data.category:
            cat_row = BlogRepository.get_category_by_name(blog_data.category)
            if cat_row:
                cat_id = cat_row["id"]
            else:
                cat_slug = blog_data.category.lower().strip().replace(" ", "-")
                cat_id = BlogRepository.create_category(
                    blog_data.category, cat_slug
                )
        else:
            cat_row = BlogRepository.get_category_by_name(existing["category"])
            cat_id = cat_row["id"]

        BlogRepository.update_blog(
            blog_id, new_title, new_slug, cat_id, new_img, new_desc
        )
        result = BlogRepository.get_by_id(blog_id)
        try:
            result["static_url"] = StaticPageService.publish_blog(result)
        except StaticPageGenerationError as err:
            result["static_generation_error"] = str(err)
        return result

    @staticmethod
    def publish_blog(blog_id: int, authorization: str):
        BlogService.validate_auth(authorization)
        blog = BlogRepository.get_by_id(blog_id)
        if not blog:
            raise HTTPException(status_code=404, detail="Blog no encontrado")
        try:
            blog["static_url"] = StaticPageService.publish_blog(blog)
        except StaticPageGenerationError as err:
            raise HTTPException(status_code=503, detail=str(err)) from err
        return blog

    @staticmethod
    def delete_blog(blog_id: int, authorization: str):
        BlogService.validate_auth(authorization)

        existing = BlogRepository.get_by_id(blog_id)
        if not existing:
            raise HTTPException(
                status_code=404, detail="El blog no fue encontrado"
            )

        BlogRepository.delete_blog(blog_id)
        return {"message": "Blog eliminado correctamente", "id": blog_id}

    @staticmethod
    def get_stats():
        total = BlogRepository.count_blogs()
        return {"total_blogs": total, "pending_comments": 12}