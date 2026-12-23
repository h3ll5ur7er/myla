### Genbeya Lite in Vietnamese: a neutral tone without a pronoun for the
### reader where one can be left out ("bạn" where it can't); precomposed
### letters (NFC). Vietnamese has one plural form, so no select on a number.

-app = Genbeya Lite

## The sidebar

app_name = { -app }
board = Bảng
wiki = Wiki
search = Tìm kiếm
epics = Epic
all_epics = Tất cả epic
no_epic = (không có epic)
commands = Lệnh
reload = Tải lại
light = Sáng
dark = Tối
language = Ngôn ngữ

## The status line

reading_board = Đang đọc bảng…
reading_tasks = Đang đọc công việc: { $n }/{ $total }…
board_status = { $tasks } công việc, { $pages } trang, { $findings } vấn đề

## The filter bar

filter_placeholder = Lọc theo ID hoặc tiêu đề
labels = Nhãn
type = Loại
priority = Độ ưu tiên
any_type = Mọi loại
any_priority = Mọi độ ưu tiên
task_count = { $n } công việc
tasks_shown = { $shown }/{ $total } công việc
clear_all = Xóa tất cả
chip_epic = epic: { $epic }
chip_no_epic = không có epic
chip_label = nhãn: { $label }
chip_type = loại: { $type }
chip_priority = độ ưu tiên: { $priority }
chip_text = “{ $text }”

## The board's columns and cards

no_tasks = Không có công việc nào
open = Mở
move_to = Chuyển sang
copy_id = Sao chép { $id }
no_title = (không có tiêu đề)

## The task pane

select_card = Chọn một thẻ để xem công việc ở đây.
close = Đóng
escape = Esc
more_findings = và { $n } vấn đề khác
checklist = Danh sách kiểm tra  { $ticked }/{ $total }
new_task = Công việc mới
status = Trạng thái
epic = Epic
file = Tệp
none = không có
title = Tiêu đề
edit_title = Nhấp để sửa tiêu đề
remove_label = Gỡ nhãn { $label }
add_label = Thêm nhãn
move_task_question = Chuyển { $id } sang { $to }?
cancel = Hủy
move = Chuyển

## The board check's findings

findings_title = Kiểm tra bảng: { $n } vấn đề
hide = Ẩn

-error = lỗi
-warning = cảnh báo

check_no_front_matter = { $where }: { -error }: không có front matter
check_no_field = { $where }: { -error }: thiếu “{ $field }”
check_bad_id = { $where }: { -error }: ID “{ $id }” không có dạng { $prefix }-<số>
check_file_name = { $where }: { -error }: ID “{ $id }” không khớp với tên tệp
check_bad_value = { $where }: { -error }: { $field } “{ $value }” không hợp lệ; các giá trị có thể dùng: { $allowed }
check_shared_id = { -error }: nhiều tệp có cùng ID { $id }: { $files }
check_evidence_heading = { $where }: { -warning }: bằng chứng nằm dưới “## { $word }”; tiêu đề mục phải là “## Evidence”
check_no_task = { $where }: { -error }: [[{ $target }]] không trỏ đến công việc nào
check_no_such_file = { $where }: { -warning }: [[{ $target }]] trỏ đến một tệp không (còn) tồn tại
check_nothing = { $where }: { -error }: [[{ $target }]] không trỏ đến công việc, trang hay tệp nào
check_unticked = { $where }: { -warning }: đã xong nhưng còn { $n } mục chưa đánh dấu
check_no_evidence = { $where }: { -warning }: { $status } nhưng không có mục “## Evidence”

## The wiki

pick_page = Hãy chọn một trang.
new_page = Trang mới

## The search

search_prompt = Nhập nội dung cần tìm trong công việc và wiki
search_placeholder = Tìm trong công việc và trang
found = { $tasks } công việc, { $pages } trang
searching = Đang tìm… đến giờ có { found }
hit_line = dòng { $line }: { $snippet }
hit_title = trong ID hoặc tiêu đề
hit_task = công việc
hit_page = trang

## The editor of a task's or a page's file

mode_rendered = Xem trước
mode_source = Mã nguồn
mode_both = Cả hai
show = Hiển thị
mode_tip = Ctrl+E: chuyển sang mã nguồn và quay lại
unsaved = Thay đổi chưa lưu
unsaved_tip = Thay đổi chưa lưu: nhấn Ctrl+S để lưu
revert = Hoàn nguyên
save = Lưu
saving = Đang lưu…
saved = Đã lưu
save_error = { $what ->
    [changed] tệp trên đĩa đã thay đổi kể từ khi được đọc
    [exists] đã có tệp mang tên này
   *[other] { $detail }
}
not_saved = Chưa lưu: { save_error }
not_made = { $file }: { save_error }
reloaded = Tệp trên đĩa đã thay đổi: đã tải lại
save_or_revert_first = Hãy lưu hoặc hoàn nguyên mã nguồn trước
reverted = Đã hoàn nguyên về tệp trên đĩa
theirs_loaded = Đã tải bản kia: các thay đổi của bạn đã bị bỏ
mine_kept = Các thay đổi của bạn được giữ lại: khi lưu sẽ ghi đè bản kia
file_text = Nội dung tệp
conflict = Tệp trên đĩa đã thay đổi trong lúc bạn đang sửa: giữ nội dung nào?
compare = So sánh
reload_theirs = Tải bản kia
keep_mine = Giữ bản của tôi
yours = Bản của bạn
on_disk = Trên đĩa

## The new file's dialog

create = Tạo
title_needed = Cần có tiêu đề
title_slash = Tiêu đề không được chứa “/”

## Questions

move_question = Chuyển sang { $to }?
unsaved_question = Tệp có thay đổi chưa lưu. Bạn có muốn lưu trước khi rời đi không?
discard = Không lưu

## The rules of the workflow

refusal = { $why ->
    [unknown] “{ $to }” không phải là trạng thái của bảng này
    [already] { $id } đã ở { $to } rồi
    [elsewhere] không phải là công việc của bảng này
   *[evidence] { $to } cần có mục “## Evidence”: hãy ghi điều chứng minh công việc đã làm
}
open_boxes = Còn { $n } ô chưa đánh dấu: vẫn chuyển { $id } sang { $to }?
tasks_open_boxes = { $n } công việc còn ô chưa đánh dấu: vẫn chuyển sang { $to }?

## What happened

stays = { $id } vẫn ở { $was }: { refusal }
several_stay = { $n } công việc không chuyển: { $reasons }
moved_but = Đã chuyển { $n } công việc sang { $to }; { $rest }
moves_undone = Đã hoàn tác { $n } lần chuyển
unreadable = Không còn đọc được: { $files }
no_front_matter = Tệp không có front matter
a_task_needs_a_title = Công việc cần có tiêu đề

link_file = { $file } là một tệp: phiên bản sau mới mở được tệp
link_heading = Một tiêu đề trong trang này: chế độ xem trước chưa cuộn đến đó được
link_nothing = [[{ $target }]] không trỏ đến công việc, trang hay tệp nào
link_outside = { $target } nằm ngoài kho mã: ứng dụng không mở được trình duyệt

## The commands (the menu and the palette)

go_board = Đến bảng
go_wiki = Đến wiki
go_filter = Đến bộ lọc
search_all = Tìm trong công việc và trang
show_commands = Hiện tất cả lệnh
back = Quay lại
forward = Tiến tới
use_light = Dùng giao diện sáng
use_dark = Dùng giao diện tối
reload_board = Tải lại bảng
clear_filter = Xóa bộ lọc
show_findings = Hiện hoặc ẩn các vấn đề của bảng
undo_move = Hoàn tác lần chuyển gần nhất
close_task = Đóng công việc
move_command = Chuyển { $id } sang { $to }
move_command_asks = Chuyển { $id } sang { $to }…
move_command_refused = Chuyển { $id } sang { $to } ({ refusal })
save_file = Lưu tệp
revert_file = Bỏ các thay đổi chưa lưu của tệp
edit_source = Sửa mã nguồn
show_rendered = Hiện bản xem trước
show_file_as = Hiển thị tệp: { $mode ->
    [source] { mode_source }
    [both] { mode_both }
   *[rendered] { mode_rendered }
}
new_task_command = Công việc mới…
new_page_command = Trang mới…
open_task = Mở { $id }: { $title }

speak = Ngôn ngữ: { $name }

## The window's title

window_title = { $name } — { $place }
window_title_filtered = { $name } — { $place } — lọc: { $filter }
place_board_task = Bảng, { $task }
place_wiki = Wiki, { $page }
place_search = Tìm kiếm “{ $query }”
