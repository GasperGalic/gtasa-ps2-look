#pragma once

#include <string.h>

#include <map>
#include <utility>
#include <vector>

#include "RoadNetwork.logic.h"
#include "RouteSearch.logic.h"

class RoadFiles {
 public:
  using Bytes = std::vector<unsigned char>;

  bool Add(const Bytes& file) {
    Header header;
    if (!Read(file, 0, header) || header.vehiclePoints > header.points)
      return false;

    bool canFit = CanHold<PointRecord>(file, header.points) &&
                  CanHold<LaneRecord>(file, header.lanes) &&
                  CanHold<LinkRecord>(file, header.links);
    if (!canFit) return false;

    Layout layout(header);
    if (layout.end > file.size()) return false;

    AddLanes(file, header, layout);
    return AddPoints(file, header, layout);
  }

  RoadMap Build() const {
    std::map<Address, int> numbers;
    for (size_t i = 0; i < points.size(); i++)
      numbers.insert({points[i].address, static_cast<int>(i)});

    RoadMap roads;
    for (const Point& point : points)
      roads.push_back({point.x, point.y, RoadsFrom(point, numbers), point.z});
    return LargestNetwork(roads);
  }

 private:
  using Address = std::pair<int, int>;

  struct Header {
    unsigned int points, vehiclePoints, walkerPoints, lanes, links;
  };

  struct PointRecord {
    unsigned int unused[2];
    short x, y, z, searchCost;
    unsigned short firstLink, area, number;
    unsigned char width, group;
    unsigned int flags;
  };

  struct LaneRecord {
    short x, y;
    unsigned short targetArea, targetNumber;
    signed char directionX, directionY;
    unsigned char flags[4];
  };

  struct LinkRecord {
    unsigned short area, number;
  };

  struct Layout {
    static const size_t Gap = 768;
    size_t points, lanes, links, laneLinks, end;

    explicit Layout(const Header& header)
        : points(sizeof(Header)),
          lanes(points + size_t{header.points} * sizeof(PointRecord)),
          links(lanes + size_t{header.lanes} * sizeof(LaneRecord)),
          laneLinks(links + size_t{header.links} * sizeof(LinkRecord) + Gap),
          end(laneLinks + size_t{header.links} * sizeof(unsigned short)) {}
  };

  struct Lanes {
    Address target;
    bool leadsToTarget, leadsAway;
  };

  struct Link {
    Address end, lanes;
  };

  struct Point {
    Address address;
    float x, y, z;
    std::vector<Link> links;
  };

  static_assert(sizeof(PointRecord) == 28, "Size in the road files");
  static_assert(sizeof(LaneRecord) == 14, "Size in the road files");

  std::vector<Point> points;
  std::map<Address, Lanes> lanes;

  template <typename Record>
  static bool CanHold(const Bytes& file, unsigned int count) {
    return count <= file.size() / sizeof(Record);
  }

  template <typename Record>
  static bool Read(const Bytes& file, size_t position, Record& record) {
    if (position + sizeof(Record) > file.size()) return false;
    memcpy(&record, &file[position], sizeof(Record));
    return true;
  }

  void AddLanes(const Bytes& file, const Header& header, const Layout& layout) {
    PointRecord first = {};
    Read(file, layout.points, first);

    for (unsigned int i = 0; i < header.lanes; i++) {
      LaneRecord record;
      Read(file, layout.lanes + i * sizeof(record), record);

      Address target = {record.targetArea, record.targetNumber};
      int toTarget = record.flags[1] & 7, away = record.flags[1] >> 3 & 7;
      lanes[{first.area, static_cast<int>(i)}] = {target, toTarget > 0,
                                                  away > 0};
    }
  }

  bool AddPoints(const Bytes& file, const Header& header,
                 const Layout& layout) {
    for (unsigned int i = 0; i < header.vehiclePoints; i++) {
      PointRecord record;
      Read(file, layout.points + i * sizeof(record), record);

      unsigned int linkCount = record.flags & 15;
      if (record.firstLink + linkCount > header.links) return false;

      bool isForBoats = (record.flags & 128) != 0;
      if (isForBoats) continue;

      Point point = {{record.area, record.number},
                     record.x / 8.0f,
                     record.y / 8.0f,
                     record.z / 8.0f,
                     {}};

      for (unsigned int j = 0; j < linkCount; j++)
        point.links.push_back(ReadLink(file, layout, record.firstLink + j));

      points.push_back(point);
    }

    return true;
  }

  static Link ReadLink(const Bytes& file, const Layout& layout, size_t index) {
    LinkRecord end;
    unsigned short lane;
    Read(file, layout.links + index * sizeof(end), end);
    Read(file, layout.laneLinks + index * sizeof(lane), lane);

    return {{end.area, end.number}, {lane >> 10, lane & 1023}};
  }

  std::vector<Road> RoadsFrom(const Point& point,
                              const std::map<Address, int>& numbers) const {
    std::vector<Road> roads;

    for (const Link& link : point.links) {
      auto end = numbers.find(link.end);
      if (end != numbers.end())
        roads.push_back({end->second, IsWrongWay(link)});
    }

    return roads;
  }

  bool IsWrongWay(const Link& link) const {
    auto found = lanes.find(link.lanes);
    if (found == lanes.end()) return false;

    const Lanes& lane = found->second;
    return lane.target == link.end ? !lane.leadsToTarget : !lane.leadsAway;
  }
};
