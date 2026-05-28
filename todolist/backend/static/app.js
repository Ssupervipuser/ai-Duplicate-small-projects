/* ==========================================================================
   app.js — Todo App Frontend (Vanilla JS)
   Task 10 — 3 modules: API Client, DOM Rendering, Event Binding
   XSS-safe: textContent only, no innerHTML
   ========================================================================== */

// ==========================================================================
// 模块 1: API 客户端
// ==========================================================================

const API_BASE = '';

/* ---- 基础 HTTP 辅助函数 ---- */

async function apiGet(path) {
  const res = await fetch(API_BASE + path);
  if (!res.ok) {
    const body = await res.json().catch(function () { return { detail: res.statusText }; });
    throw new Error(body.detail || '请求失败');
  }
  // 204 No Content
  if (res.status === 204) return;
  return res.json();
}

async function apiPost(path, data) {
  const res = await fetch(API_BASE + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const body = await res.json().catch(function () { return { detail: res.statusText }; });
    throw new Error(body.detail || '请求失败');
  }
  if (res.status === 204) return;
  return res.json();
}

async function apiPut(path, data) {
  const res = await fetch(API_BASE + path, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const body = await res.json().catch(function () { return { detail: res.statusText }; });
    throw new Error(body.detail || '请求失败');
  }
  if (res.status === 204) return;
  return res.json();
}

async function apiDelete(path) {
  const res = await fetch(API_BASE + path, { method: 'DELETE' });
  if (!res.ok) {
    const body = await res.json().catch(function () { return { detail: res.statusText }; });
    throw new Error(body.detail || '请求失败');
  }
  if (res.status === 204) return;
  return res.json();
}

/* ---- 任务 API ---- */

async function fetchTodos(filters) {
  var params = new URLSearchParams();
  if (filters) {
    if (filters.category_id) params.set('category_id', filters.category_id);
    if (filters.tag_id) params.set('tag_id', filters.tag_id);
    if (filters.completed !== undefined && filters.completed !== null && filters.completed !== '') {
      params.set('completed', filters.completed);
    }
  }
  var qs = params.toString();
  return apiGet('/api/v1/todos' + (qs ? '?' + qs : ''));
}

async function createTodo(title, categoryId, tagNames) {
  var data = { title: title };
  if (categoryId) data.category_id = categoryId;
  if (tagNames && tagNames.length > 0) data.tag_names = tagNames;
  return apiPost('/api/v1/todos', data);
}

async function updateTodo(id, data) {
  return apiPut('/api/v1/todos/' + id, data);
}

async function deleteTodo(id) {
  return apiDelete('/api/v1/todos/' + id);
}

async function addTagToTodo(todoId, name) {
  return apiPost('/api/v1/todos/' + todoId + '/tags', { name: name });
}

async function removeTagFromTodo(todoId, tagId) {
  return apiDelete('/api/v1/todos/' + todoId + '/tags/' + tagId);
}

/* ---- 分类 API ---- */

async function fetchCategories() {
  return apiGet('/api/v1/categories/');
}

async function createCategory(name) {
  return apiPost('/api/v1/categories/', { name: name });
}

async function deleteCategory(id) {
  return apiDelete('/api/v1/categories/' + id);
}

/* ---- 标签 API ---- */

async function fetchTags() {
  return apiGet('/api/v1/tags');
}

async function deleteTag(id) {
  return apiDelete('/api/v1/tags/' + id);
}

// ==========================================================================
// 模块 2: DOM 渲染
// ==========================================================================

/* ---- 颜色辅助 ---- */

var TAG_COLORS = ['blue', 'pink', 'green', 'yellow'];

function getTagColor(name) {
  var hash = 0;
  for (var i = 0; i < name.length; i++) {
    hash = name.charCodeAt(i) + ((hash << 5) - hash);
  }
  return TAG_COLORS[Math.abs(hash) % TAG_COLORS.length];
}

var CATEGORY_BADGE_CLASSES = [
  '',                  // 默认蓝色（无 modifier）
  'category-badge--purple',
  'category-badge--pink',
  'category-badge--green',
];

function getCategoryBadgeClass(categoryId) {
  if (!categoryId) return '';
  return CATEGORY_BADGE_CLASSES[(categoryId - 1) % CATEGORY_BADGE_CLASSES.length];
}

/* ---- 解析标签输入 ---- */

function parseTagInput(value) {
  return value.split(',')
    .map(function (s) { return s.trim(); })
    .filter(function (s) { return s.length > 0; });
}

/* ---- Toast 通知 ---- */

var toastTimer = null;

function showToast(message, type) {
  if (toastTimer) {
    clearTimeout(toastTimer);
    toastTimer = null;
  }
  var existing = document.querySelector('.toast-notification');
  if (existing) existing.remove();

  var toast = document.createElement('div');
  toast.className = 'toast-notification';
  if (type === 'error') toast.classList.add('toast-notification--error');
  if (type === 'success') toast.classList.add('toast-notification--success');

  toast.textContent = message;
  document.body.appendChild(toast);

  // 2 秒后自动消失
  toastTimer = setTimeout(function () {
    if (toast.parentNode) toast.parentNode.removeChild(toast);
    toastTimer = null;
  }, 2000);
}

/* ---- 空状态 ---- */

function showEmptyState(visible) {
  var el = document.getElementById('empty-state');
  if (!el) return;
  el.style.display = visible ? '' : 'none';
}

/* ---- 渲染任务列表 ---- */

function renderTodoList(todos) {
  var container = document.getElementById('todo-list');
  if (!container) return;

  // 清空容器
  while (container.firstChild) {
    container.removeChild(container.firstChild);
  }

  if (!todos || todos.length === 0) {
    showEmptyState(true);
    return;
  }
  showEmptyState(false);

  todos.forEach(function (todo) {
    var card = document.createElement('div');
    card.className = 'todo-card';
    if (todo.completed) card.classList.add('completed');
    card.dataset.id = todo.id;

    // --- Checkbox ---
    var checkbox = document.createElement('input');
    checkbox.type = 'checkbox';
    checkbox.className = 'todo-checkbox';
    checkbox.checked = !!todo.completed;

    // --- Title ---
    var titleEl = document.createElement('span');
    titleEl.className = 'todo-title';
    titleEl.textContent = todo.title;

    // --- Category badge ---
    var badge = null;
    if (todo.category_name) {
      badge = document.createElement('span');
      var badgeClass = 'category-badge';
      var modifier = getCategoryBadgeClass(todo.category_id);
      if (modifier) badgeClass += ' ' + modifier;
      badge.className = badgeClass;
      badge.textContent = todo.category_name;
    }

    // --- Tags ---
    var tagContainer = null;
    if (todo.tags && todo.tags.length > 0) {
      tagContainer = document.createElement('span');
      tagContainer.className = 'todo-tags';
      todo.tags.forEach(function (tag) {
        var chip = document.createElement('span');
        var chipClass = 'tag-chip tag-chip--' + getTagColor(tag.name);
        chip.className = chipClass;
        chip.textContent = tag.name;

        // 移除标签按钮
        var removeBtn = document.createElement('button');
        removeBtn.type = 'button';
        removeBtn.className = 'tag-chip-remove';
        removeBtn.textContent = '\u00D7'; // ×
        removeBtn.dataset.todoId = todo.id;
        removeBtn.dataset.tagId = tag.id;
        chip.appendChild(removeBtn);

        tagContainer.appendChild(chip);
      });
    }

    // --- Actions ---
    var actions = document.createElement('div');
    actions.className = 'todo-actions';

    var editBtn = document.createElement('button');
    editBtn.className = 'todo-edit-btn';
    editBtn.textContent = '\u7F16\u8F91'; // 编辑
    editBtn.dataset.id = todo.id;

    var deleteBtn = document.createElement('button');
    deleteBtn.className = 'todo-delete-btn';
    deleteBtn.textContent = '\u5220\u9664'; // 删除
    deleteBtn.dataset.id = todo.id;

    actions.appendChild(editBtn);
    actions.appendChild(deleteBtn);

    // --- Assemble card ---
    card.appendChild(checkbox);
    card.appendChild(titleEl);
    if (badge) card.appendChild(badge);
    if (tagContainer) card.appendChild(tagContainer);
    card.appendChild(actions);

    container.appendChild(card);
  });
}

/* ---- 渲染分类下拉（多个 select 元素） ---- */

function renderCategories(selects) {
  if (!selects || selects.length === 0) return;

  // 获取分类列表
  fetchCategories().then(function (categories) {
    selects.forEach(function (selectId) {
      var sel = document.getElementById(selectId);
      if (!sel) return;

      // 保留第一个 option（全部/无分类）
      var firstOption = sel.options[0];
      while (sel.options.length > 0) {
        sel.remove(0);
      }
      if (firstOption) sel.appendChild(firstOption);

      (categories || []).forEach(function (cat) {
        var opt = document.createElement('option');
        opt.value = cat.id;
        opt.textContent = cat.name;
        sel.appendChild(opt);
      });
    });
  }).catch(function (err) {
    console.error('加载分类失败:', err);
  });
}

/* ---- 渲染标签过滤下拉 ---- */

function renderTagsFilter() {
  var sel = document.getElementById('filter-tag');
  if (!sel) return;

  fetchTags().then(function (tags) {
    while (sel.options.length > 0) {
      sel.remove(0);
    }
    var allOpt = document.createElement('option');
    allOpt.value = '';
    allOpt.textContent = '全部标签';
    sel.appendChild(allOpt);

    (tags || []).forEach(function (tag) {
      var opt = document.createElement('option');
      opt.value = tag.id;
      opt.textContent = tag.name;
      sel.appendChild(opt);
    });
  }).catch(function (err) {
    console.error('加载标签失败:', err);
  });
}

/* ---- 渲染分类管理列表 ---- */

function renderCategoryManagementList() {
  var listEl = document.getElementById('category-list');
  if (!listEl) return;

  fetchCategories().then(function (categories) {
    while (listEl.firstChild) {
      listEl.removeChild(listEl.firstChild);
    }

    (categories || []).forEach(function (cat) {
      var li = document.createElement('li');

      var nameSpan = document.createElement('span');
      nameSpan.textContent = cat.name;

      var delBtn = document.createElement('button');
      delBtn.className = 'category-delete-btn';
      delBtn.textContent = '删除';
      delBtn.dataset.id = cat.id;

      li.appendChild(nameSpan);
      li.appendChild(delBtn);
      listEl.appendChild(li);
    });
  }).catch(function (err) {
    console.error('加载分类列表失败:', err);
  });
}

// ==========================================================================
// 模块 3: 事件绑定与初始化
// ==========================================================================

document.addEventListener('DOMContentLoaded', function () {
  // ---- 状态变量 ----
  var editingTodoId = null;

  // ---- DOM 引用 ----
  var newTodoInput = document.getElementById('new-todo-input');
  var addTodoBtn = document.getElementById('add-todo-btn');
  var categorySelect = document.getElementById('category-select');
  var tagInput = document.getElementById('tag-input');

  var filterCategory = document.getElementById('filter-category');
  var filterTag = document.getElementById('filter-tag');
  var filterStatus = document.getElementById('filter-status');

  var editModal = document.getElementById('edit-modal');
  var editTodoInput = document.getElementById('edit-todo-input');
  var editCategorySelect = document.getElementById('edit-category-select');
  var saveEditBtn = document.getElementById('save-edit-btn');
  var cancelEditBtn = document.getElementById('cancel-edit-btn');

  var newCategoryInput = document.getElementById('new-category-input');
  var addCategoryBtn = document.getElementById('add-category-btn');

  /* ---- 加载任务列表 ---- */

  function loadTodos() {
    var filters = {};
    if (filterCategory && filterCategory.value) filters.category_id = filterCategory.value;
    if (filterTag && filterTag.value) filters.tag_id = filterTag.value;
    if (filterStatus && filterStatus.value !== 'all') {
      filters.completed = filterStatus.value === 'completed';
    }

    fetchTodos(filters).then(function (todos) {
      renderTodoList(todos);
    }).catch(function (err) {
      showToast('加载任务失败: ' + err.message, 'error');
    });
  }

  /* ---- 刷新全部数据 ---- */

  function refreshAll() {
    renderCategoryManagementList();
    renderTagsFilter();
    loadTodos();
  }

  /* ---- 添加任务 ---- */

  function handleAddTodo() {
    var title = newTodoInput.value.trim();
    if (!title) {
      showToast('请输入任务标题', 'error');
      return;
    }

    var categoryId = categorySelect.value ? Number(categorySelect.value) : null;
    var tagNames = parseTagInput(tagInput.value);

    createTodo(title, categoryId, tagNames).then(function () {
      newTodoInput.value = '';
      tagInput.value = '';
      // 重置分类选择
      if (categorySelect.selectedIndex) categorySelect.selectedIndex = 0;
      showToast('任务添加成功', 'success');
      loadTodos();
      renderTagsFilter(); // 可能有新标签
    }).catch(function (err) {
      showToast('添加失败: ' + err.message, 'error');
    });
  }

  /* ---- 切换完成状态 ---- */

  function handleToggleComplete(todoId, completed) {
    updateTodo(todoId, { completed: completed }).then(function () {
      loadTodos();
    }).catch(function (err) {
      showToast('更新失败: ' + err.message, 'error');
    });
  }

  /* ---- 编辑任务 ---- */

  function openEditModal(todoId) {
    editingTodoId = todoId;

    // 从已有列表中获取当前数据（也可以直接 API GET）
    var cards = document.querySelectorAll('.todo-card');
    var currentTodo = null;
    cards.forEach(function (card) {
      if (Number(card.dataset.id) === todoId) {
        var titleEl = card.querySelector('.todo-title');
        currentTodo = {
          title: titleEl ? titleEl.textContent : '',
          completed: card.classList.contains('completed'),
        };
      }
    });

    // 如果未从 DOM 获取到，则请求 API
    var fillModal = function (todo) {
      editTodoInput.value = todo.title || '';
      // 设置分类选中
      if (editCategorySelect) {
        for (var i = 0; i < editCategorySelect.options.length; i++) {
          if (Number(editCategorySelect.options[i].value) === todo.category_id) {
            editCategorySelect.selectedIndex = i;
            break;
          }
        }
      }
      editModal.showModal();
    };

    if (currentTodo) {
      fillModal(currentTodo);
    } else {
      apiGet('/api/v1/todos/' + todoId).then(function (todo) {
        fillModal(todo);
      }).catch(function (err) {
        showToast('加载任务详情失败', 'error');
      });
    }
  }

  function handleSaveEdit() {
    if (editingTodoId === null) return;

    var title = editTodoInput.value.trim();
    if (!title) {
      showToast('任务标题不能为空', 'error');
      return;
    }

    var data = { title: title };
    var categoryId = editCategorySelect.value ? Number(editCategorySelect.value) : null;
    data.category_id = categoryId;

    updateTodo(editingTodoId, data).then(function () {
      editModal.close();
      editingTodoId = null;
      showToast('任务已更新', 'success');
      loadTodos();
    }).catch(function (err) {
      showToast('更新失败: ' + err.message, 'error');
    });
  }

  function handleCancelEdit() {
    editModal.close();
    editingTodoId = null;
  }

  /* ---- 删除任务 ---- */

  function handleDeleteTodo(todoId) {
    deleteTodo(todoId).then(function () {
      showToast('任务已删除', 'success');
      loadTodos();
    }).catch(function (err) {
      showToast('删除失败: ' + err.message, 'error');
    });
  }

  /* ---- 移除标签 ---- */

  function handleRemoveTag(todoId, tagId) {
    removeTagFromTodo(todoId, tagId).then(function () {
      loadTodos();
    }).catch(function (err) {
      showToast('移除标签失败: ' + err.message, 'error');
    });
  }

  /* ---- 事件绑定 ---- */

  // 添加任务
  if (addTodoBtn) {
    addTodoBtn.addEventListener('click', handleAddTodo);
  }
  if (newTodoInput) {
    newTodoInput.addEventListener('keypress', function (e) {
      if (e.key === 'Enter') handleAddTodo();
    });
  }

  // 筛选变化
  if (filterCategory) {
    filterCategory.addEventListener('change', loadTodos);
  }
  if (filterTag) {
    filterTag.addEventListener('change', loadTodos);
  }
  if (filterStatus) {
    filterStatus.addEventListener('change', loadTodos);
  }

  // 编辑弹窗
  if (saveEditBtn) {
    saveEditBtn.addEventListener('click', handleSaveEdit);
  }
  if (cancelEditBtn) {
    cancelEditBtn.addEventListener('click', handleCancelEdit);
  }
  if (editModal) {
    editModal.addEventListener('close', function () {
      editingTodoId = null;
    });
    // Enter 键保存
    if (editTodoInput) {
      editTodoInput.addEventListener('keypress', function (e) {
        if (e.key === 'Enter') handleSaveEdit();
      });
    }
  }

  // 点击分类管理添加按钮
  if (addCategoryBtn && newCategoryInput) {
    addCategoryBtn.addEventListener('click', function () {
      var name = newCategoryInput.value.trim();
      if (!name) {
        showToast('请输入分类名称', 'error');
        return;
      }
      createCategory(name).then(function () {
        newCategoryInput.value = '';
        showToast('分类已添加', 'success');
        // 刷新分类下拉和管理列表
        renderCategories(['category-select', 'edit-category-select', 'filter-category']);
        renderCategoryManagementList();
      }).catch(function (err) {
        showToast('添加分类失败: ' + err.message, 'error');
      });
    });
    newCategoryInput.addEventListener('keypress', function (e) {
      if (e.key === 'Enter') addCategoryBtn.click();
    });
  }

  // ---- 事件委托（处理动态生成的元素）----

  document.addEventListener('click', function (e) {
    var target = e.target;

    // 编辑按钮
    if (target.classList.contains('todo-edit-btn')) {
      var id = Number(target.dataset.id);
      if (id) openEditModal(id);
      return;
    }

    // 删除按钮
    if (target.classList.contains('todo-delete-btn')) {
      var id = Number(target.dataset.id);
      if (id) handleDeleteTodo(id);
      return;
    }

    // 复选框切换完成状态
    if (target.classList.contains('todo-checkbox')) {
      var card = target.closest('.todo-card');
      if (card) {
        var id = Number(card.dataset.id);
        if (id) handleToggleComplete(id, target.checked);
      }
      return;
    }

    // 标签移除按钮
    if (target.classList.contains('tag-chip-remove')) {
      var todoId = Number(target.dataset.todoId);
      var tagId = Number(target.dataset.tagId);
      if (todoId && tagId) handleRemoveTag(todoId, tagId);
      return;
    }

    // 分类管理删除按钮
    if (target.classList.contains('category-delete-btn')) {
      var id = Number(target.dataset.id);
      if (id) {
        deleteCategory(id).then(function () {
          showToast('分类已删除', 'success');
          renderCategories(['category-select', 'edit-category-select', 'filter-category']);
          renderCategoryManagementList();
          loadTodos(); // 分类变更可能影响任务展示
        }).catch(function (err) {
          showToast('删除分类失败: ' + err.message, 'error');
        });
      }
      return;
    }
  });

  /* ---- 初始化加载 ---- */

  // 填充分类下拉
  renderCategories(['category-select', 'edit-category-select', 'filter-category']);

  // 渲染分类管理列表
  renderCategoryManagementList();

  // 渲染标签过滤
  renderTagsFilter();

  // 加载任务列表
  loadTodos();

  showToast('欢迎使用任务管理', 'success');
});
