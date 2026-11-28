import type { PostDocument } from '@editor/model/editor.model';
import { apiRequest } from '@shared/service/api-client.service';

export interface AdminBlogSummary {
  id: number;
  title: string;
  slug: string;
  category: string;
  status: PostDocument['status'];
}

export interface AdminBlog extends AdminBlogSummary {
  image_url: string | null;
  description: string;
  content_json: PostDocument | null;
  static_generation_error?: string;
}

interface BlogPayload {
  title: string;
  slug: string;
  category: string;
  image_url: string | null;
  description: string;
  status: PostDocument['status'];
  content_json: PostDocument;
}

function toPayload(document: PostDocument): BlogPayload {
  const image = document.coverEnabled ? document.coverImage.trim() : '';
  return {
    title: document.title.trim(),
    slug: document.slug.trim(),
    category: document.category.trim(),
    image_url: /^https?:\/\//i.test(image) ? image : null,
    description: document.excerpt,
    status: document.status,
    content_json: document,
  };
}

export const blogApiService = {
  list(): Promise<AdminBlogSummary[]> {
    return apiRequest<AdminBlogSummary[]>('/admin/blogs');
  },

  load(blogId: number): Promise<AdminBlog> {
    return apiRequest<AdminBlog>(`/admin/blogs/${blogId}`);
  },

  save(blogId: number | null, document: PostDocument): Promise<AdminBlog> {
    const path = blogId === null ? '/blogs' : `/blogs/${blogId}`;
    return apiRequest<AdminBlog>(path, {
      method: blogId === null ? 'POST' : 'PUT',
      body: JSON.stringify(toPayload(document)),
    });
  },

  publish(blogId: number): Promise<AdminBlog> {
    return apiRequest<AdminBlog>(`/blogs/${blogId}/publish`, {
      method: 'POST',
    });
  },
};
