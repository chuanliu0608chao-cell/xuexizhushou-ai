"""A finished podcast episode starts the next playable one, including the next list page."""
from pathlib import Path
import subprocess
import tempfile

from test_episode_bookmark import ROOT, PRELUDE, function


def program():
    source = (ROOT / 'main/apps/podcast/app_podcast.cc').read_text(encoding='utf-8')
    code = '#include <atomic>\n#include <vector>\n' + PRELUDE + '''
unsigned podcast::match_program(const ProgramList &p,const char*) { return p.count; }
EpisodePlayback playback{};
EpisodePlayback radio_player_episode() { return playback; }
bool radio_player_is_playing() { return false; }
void radio_player_set_playing(bool) {}
'''
    code += source[source.index('namespace podcast {'):source.index('Session *session;')]
    code += '''Request *request{};
void fetch_task(void*) {} unsigned meter_value[18]{};
void save_recent(Session &v, const Recent &r) { v.recent=r; }
void open_program(Session &) {}
'''
    for sig in ('bool episode_request(const Session &v, uint32_t retry_episode)',
                'bool fetch(Session &v, unsigned page = 1, uint32_t retry_episode = 0, Landing landing = Landing::Bookmark)',
                'void play(Session &v)',
                'NextEpisode following_episode(const Page &page, unsigned finished, unsigned page_number)',
                'bool play_following(Session &v, unsigned finished)',
                'bool finish_fetch(Session &v)'):
        code += function(source, sig)
    return code + '} }\n' + r'''
using namespace podcast;
constexpr uint32_t kDay = 86400, kEpoch = 1700000000;
constexpr auto kNew = PageOrder::NewestFirst, kOld = PageOrder::OldestFirst;

struct Item { uint32_t id, day; bool free = true; };
struct Show { PageOrder order; std::vector<Item> items; };

void fill_page(Page &page, const Show &show, unsigned page_number) {
    page = {};
    page.order = show.order;
    page.total = show.items.size();
    for (std::size_t i = (page_number - 1) * kPageSize; i < show.items.size() && page.count < kPageSize; ++i) {
        const auto &item = show.items[i];
        auto &ep = page.episodes[page.count++];
        ep.id = item.id;
        ep.created = kEpoch + item.day * kDay;
        ep.paid = !item.free;
        ep.url.reset(new char[16]);
        std::snprintf(ep.url.get(), 16, "ep-%u", unsigned(item.id));
    }
}

void answer(Session &v, const Show &show) {
    assert(request && !request->done);
    fill_page(request->result, show, request->page);
    request->ok = request->done = true;
    assert(finish_fetch(v));
}

void start(Session &v, const Show &show, unsigned page, unsigned selected) {
    delete request;
    request = nullptr;
    v = Session{};
    v.view = View::Player;
    v.page = page;
    v.selected = selected;
    v.programs.count = 1;
    v.programs.items[0].id = 10;
    std::snprintf(v.programs.items[0].title, sizeof(v.programs.items[0].title), "show");
    fill_page(v.page_data, show, page);
    v.bookmark = {v.page_data.episodes[selected].id, page, kFinishedBookmark};
    url.clear();
    play_following(v, selected);
    while (request) answer(v, show);
}

int main() {
    Session v{};
    Show newest{kNew, {{5, 5}, {4, 4}, {3, 3}, {2, 2}, {1, 1}}};
    start(v, newest, 1, 1);  // finished id 4, next newer is 5
    assert(url == "ep-5" && v.selected == 0 && v.view == View::Player && !v.advancing);

    start(v, newest, 2, 0);  // finished first item of page 2 (id 2), hop to page 1
    assert(url == "ep-3" && v.page == 1 && v.selected == 2);

    Show oldest{kOld, {{1, 1}, {2, 2}, {3, 3}, {4, 4}, {5, 5}}};
    start(v, oldest, 1, 2);  // finished last item of page 1, hop to page 2
    assert(url == "ep-4" && v.page == 2 && v.selected == 0);

    Show paid{kNew, {{6, 6}, {5, 5, false}, {4, 4}, {3, 3}}};
    start(v, paid, 1, 2);  // skip the paid newer episode
    assert(url == "ep-6" && v.selected == 0);

    start(v, newest, 1, 0);  // already the newest
    assert(url.empty() && !v.advancing && v.message && std::strstr(v.message, "新单集"));

    Show unknown{PageOrder::Unknown, {{3, 3}, {2, 2}, {1, 1}, {9, 9}}};
    start(v, unknown, 1, 0);
    assert(url == "ep-2" && v.selected == 1);
    start(v, unknown, 1, 2);
    assert(url == "ep-9" && v.page == 2 && v.selected == 0);

    delete request;
    request = nullptr;
    puts("Podcast autoplay: next newer episode, page hop, paid skip, list end, unknown order PASS");
    return 0;
}
'''


with tempfile.TemporaryDirectory(prefix='podcast-autoplay-') as directory:
    test = Path(directory) / 'podcast.cc'
    binary = Path(directory) / 'podcast'
    test.write_text(program(), encoding='utf-8')
    subprocess.run(['c++', '-std=c++17', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=address,undefined', '-I' + str(ROOT / 'main'),
                    str(test), '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
