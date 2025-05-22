import { 
    Box, 
    Heading, 
    IconButton, 
    useDisclosure, 
    HStack, 
    Flex, 
    Card, Stack, Text, NativeSelect, Button, Container,
    SimpleGrid
  } from "@chakra-ui/react"
  import { Eye } from 'lucide-react';
  import { useEffect, useState, useRef } from "react"
  import { createFileRoute } from "@tanstack/react-router"
  import { BarChart2, AlertTriangle, Car, Construction, CloudRain } from 'lucide-react';
  import CustomDrawer from "@/components/Map/CustomDrawer";
  import { HeaderMenu } from "@/components/Cctv/HeaderMenu";
  import MapComponent from "@/components/Map/MapComponent";
  import CamChartForTime from "@/components/Chatrs/CamChartForTime";
  import { StatCard } from "@/components/Cctv/StatCard";
  
  export const Route = createFileRoute("/_layout/cctv")({
    component: Cctv,
  })

  function Cctv() {
    const [positionFilter, setPositionFilter] = useState("last_hour");
    return (
        <>
        <Container maxW="full">
            <Flex justify="space-between" align="center" mb={4}>
                <Box>
                    <Heading>مراقبة الكاميرات</Heading>
                    <Text>نظام المراقبة بالذكاء الاصطناعي</Text>
                </Box>
                <Box>
                    <HeaderMenu setPositionFilter={setPositionFilter} />
                </Box>
            </Flex>
            <SimpleGrid columns={4} gap={12} mx={"4"}>
                <StatCard
                    title="الكاميرات المركبة"
                    value="2"
                    change={12}
                    icon={Eye}
                    color="blue"
                />
                <StatCard
                    title="الكاميرات المركبة"
                    value="10"
                    change={12}
                    icon={Eye}
                    color="blue"
                />
                <StatCard
                    title="الكاميرات المركبة"
                    value="10"
                    change={12}
                    icon={Car}
                    color="blue"
                />
                <StatCard
                    title="الكاميرات المركبة"
                    value="10"
                    change={12}
                    icon={Car}
                    color="blue"
                />
            </SimpleGrid>
        </Container>
        </>
    )
  }