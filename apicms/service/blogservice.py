from datetime import datetime
import re
import unicodedata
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
    def _slugify(value: str) -> str:
        normalized = unicodedata.normalize("NFKD", value)
        ascii_value = normalized.encode("ascii", "ignore").decode("ascii")
        slug = re.sub(r"[^a-z0-9]+", "-", ascii_value.lower())
        return re.sub(r"-+", "-", slug).strip("-")

    @staticmethod
    def get_all_blogs(category: str = None):
        return BlogRepository.get_all(category)

    @staticmethod
    def get_admin_blogs(category: str = None):
        return BlogRepository.get_all(category, include_unpublished=True)

    @staticmethod
    def get_blog_by_id(blog_id: int):
        blog = BlogRepository.get_by_id(blog_id)
        if not blog:
            raise HTTPException(status_code=404, detail="Blog no encontrado")
        return blog

    @staticmethod
    def get_admin_blog_by_id(blog_id: int):
        blog = BlogRepository.get_by_id(blog_id, include_unpublished=True)
        if not blog:
            raise HTTPException(status_code=404, detail="Blog no encontrado")
        return blog

    @staticmethod
    def create_blog(blog: BlogCreate, user_id: int):
        slug = BlogService._slugify(blog.slug or blog.title)
        if not slug:
            raise HTTPException(
                status_code=422,
                detail="El artículo requiere un slug válido.",
            )
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cat_row = BlogRepository.get_category_by_name(blog.category)
        if cat_row:
            category_id = cat_row["id"]
        else:
            cat_slug = blog.category.lower().strip().replace(" ", "-")
            category_id = BlogRepository.create_category(
                blog.category, cat_slug
            )

        try:
            new_id = BlogRepository.create_blog(
                blog.title,
                slug,
                category_id,
                blog.image_url or "",
                blog.description,
                blog.content_json,
                blog.status,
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
            "image_url": blog.image_url or "",
            "description": blog.description,
            "content_json": blog.content_json,
            "status": blog.status,
            "created_at": now,
        }
        if blog.status == "published":
            try:
                result["static_url"] = StaticPageService.publish_blog(result)
            except StaticPageGenerationError as err:
                result["static_generation_error"] = str(err)
        return result

    @staticmethod
    def update_blog(blog_id: int, blog_data: BlogUpdate):
        existing = BlogRepository.get_by_id(blog_id, include_unpublished=True)
        if not existing:
            raise HTTPException(status_code=404, detail="Blog no encontrado")

        new_title = (
            blog_data.title
            if blog_data.title is not None
            else existing["title"]
        )
        new_slug = BlogService._slugify(
            blog_data.slug.strip()
            if blog_data.slug and blog_data.slug.strip()
            else new_title
        )
        if not new_slug:
            raise HTTPException(
                status_code=422,
                detail="El artículo requiere un slug válido.",
            )
        new_desc = (
            blog_data.description
            if blog_data.description is not None
            else existing["description"]
        )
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

        content_json = (
            blog_data.content_json
            if blog_data.content_json is not None
            else existing["content_json"]
        )
        status = blog_data.status or existing["status"]
        try:
            BlogRepository.update_blog(
                blog_id,
                new_title,
                new_slug,
                cat_id,
                new_img or "",
                new_desc,
                content_json,
                status,
            )
        except mysql.connector.Error as err:
            if err.errno == 1062:
                raise HTTPException(
                    status_code=409,
                    detail="Ya existe un blog con ese título (slug duplicado).",
                ) from err
            raise
        result = BlogRepository.get_by_id(blog_id, include_unpublished=True)
        if status == "published":
            try:
                result["static_url"] = StaticPageService.publish_blog(result)
            except StaticPageGenerationError as err:
                result["static_generation_error"] = str(err)
        return result

    @staticmethod
    def publish_blog(blog_id: int):
        blog = BlogRepository.get_by_id(blog_id, include_unpublished=True)
        if not blog:
            raise HTTPException(status_code=404, detail="Blog no encontrado")
        if isinstance(blog.get("content_json"), dict):
            blog["content_json"]["status"] = "published"
        try:
            blog["static_url"] = StaticPageService.publish_blog(blog)
        except StaticPageGenerationError as err:
            raise HTTPException(status_code=503, detail=str(err)) from err
        BlogRepository.update_status(blog_id, "published")
        blog["status"] = "published"
        return blog

    @staticmethod
    def delete_blog(blog_id: int):
        existing = BlogRepository.get_by_id(blog_id, include_unpublished=True)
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